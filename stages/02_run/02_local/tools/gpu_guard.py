"""GPU heat safety for local model runs. It never ends a run: it waits for the GPU to cool.

Thresholds come from stages/02_run/02_local/references/safety.yaml:

  temperature >= warn_c      print a warning, keep going
  temperature >= pause_c     let the current answer finish, then wait until <= resume_c before the next test
  temperature >= critical_c  cut the current generation off at once, wait until <= critical_resume_c,
                             then run the same test again from the start (up to max_thermal_retries)

Plus: a cool-down pause between local tests, a forced break after max_continuous_minutes of work,
and a CSV log of every reading (stages/02_run/02_local/output/_logs/gpu-temps.csv).

Sensors: nvidia-smi (NVIDIA), rocm-smi (AMD), powermetrics thermal pressure (Apple Silicon,
needs passwordless sudo for powermetrics; see stages/02_run/02_local/CONTEXT.md). AITESTER_FAKE_GPU="70,85,91,60" replays
fake temperatures (used by selftest).

Run it alone to watch your GPU:  python stages/02_run/02_local/tools/gpu_guard.py
"""
from __future__ import annotations

import csv
import json
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class Reading:
    ok: bool
    temp_c: float | None = None              # hottest GPU
    per_gpu: list = field(default_factory=list)
    power_w: float | None = None
    mem_used_mb: float | None = None
    mem_total_mb: float | None = None
    util_pct: float | None = None
    note: str = ""


# ---------------------------------------------------------------- sensors

def _run(cmd: list[str], timeout: float = 10) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True).stdout


def _num(s):
    try:
        return float(str(s).strip().split()[0])
    except (ValueError, IndexError):
        return None


def read_nvidia(gpus: list[int] | None) -> Reading:
    out = _run(["nvidia-smi", "--query-gpu=index,temperature.gpu,power.draw,memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits"])
    rows = []
    for line in out.strip().splitlines():
        idx, temp, power, used, total, util = [x.strip() for x in line.split(",")[:6]]
        if gpus and int(idx) not in gpus:
            continue
        rows.append((int(idx), _num(temp), _num(power), _num(used), _num(total), _num(util)))
    if not rows or all(r[1] is None for r in rows):
        return Reading(ok=False, note="nvidia-smi returned no temperature")
    hot = max(rows, key=lambda r: r[1] or -1)
    return Reading(ok=True, temp_c=hot[1], per_gpu=[r[1] for r in rows], power_w=hot[2],
                   mem_used_mb=hot[3], mem_total_mb=hot[4], util_pct=hot[5])


def read_amd(gpus: list[int] | None) -> Reading:
    out = _run(["rocm-smi", "--showtemp", "--showpower", "--showmemuse", "--json"])
    data = json.loads(out)
    temps, power = [], None
    for key, card in data.items():
        if not key.startswith("card"):
            continue
        idx = int(re.sub(r"\D", "", key) or 0)
        if gpus and idx not in gpus:
            continue
        # Prefer the hottest sensor rocm-smi reports (junction/hotspot runs hotter than edge).
        vals = [_num(v) for k, v in card.items() if "temperature" in k.lower()]
        vals = [v for v in vals if v is not None]
        if vals:
            temps.append(max(vals))
        for k, v in card.items():
            if "power" in k.lower() and _num(v) is not None:
                power = max(power or 0, _num(v))
    if not temps:
        return Reading(ok=False, note="rocm-smi returned no temperature")
    return Reading(ok=True, temp_c=max(temps), per_gpu=temps, power_w=power)


# Apple Silicon exposes no plain GPU temperature; powermetrics reports thermal pressure.
# Each level maps to a stand-in temperature so the same thresholds apply.
APPLE_PRESSURE = {"nominal": 60.0, "moderate": 82.0, "fair": 82.0, "heavy": 87.0,
                  "serious": 87.0, "trapping": 92.0, "critical": 92.0, "sleeping": 92.0}


def read_apple(_gpus) -> Reading:
    out = _run(["sudo", "-n", "powermetrics", "--samplers", "thermal", "-n", "1", "-i", "200"], timeout=15)
    m = re.search(r"pressure level:\s*(\w+)", out, re.I)
    if not m:
        return Reading(ok=False, note="powermetrics gave no thermal pressure")
    level = m.group(1).lower()
    t = APPLE_PRESSURE.get(level, 87.0)
    return Reading(ok=True, temp_c=t, per_gpu=[t], note=f"thermal pressure: {level} (stand-in temperature)")


class FakeSensor:
    """Replays AITESTER_FAKE_GPU temperatures, one per reading; the last one repeats."""

    def __init__(self, spec: str):
        self.values = [float(x) for x in spec.split(",") if x.strip()]
        self.i = 0
        self.lock = threading.Lock()

    def __call__(self, _gpus) -> Reading:
        with self.lock:
            v = self.values[min(self.i, len(self.values) - 1)]
            self.i += 1
        return Reading(ok=True, temp_c=v, per_gpu=[v], note="fake sensor")


def detect_backend(choice: str = "auto"):
    """Return (name, reader) or ("none", None)."""
    if os.environ.get("AITESTER_FAKE_GPU"):
        return "fake", FakeSensor(os.environ["AITESTER_FAKE_GPU"])
    choice = (choice or "auto").lower()
    candidates = {
        "nvidia": (shutil.which("nvidia-smi"), read_nvidia),
        "amd": (shutil.which("rocm-smi"), read_amd),
        "apple": (platform.system() == "Darwin" and platform.machine() == "arm64", read_apple),
    }
    order = [choice] if choice in candidates else ["nvidia", "amd", "apple"]
    if choice == "none":
        return "none", None
    for name in order:
        available, reader = candidates[name]
        if not available:
            continue
        try:
            if reader(None).ok:
                return name, reader
        except Exception:
            continue
    return "none", None


# ---------------------------------------------------------------- guard

class GpuGuard:
    def __init__(self, safety: dict, log_path: Path | None, enabled: bool = True, say=print):
        s = safety or {}
        self.warn_c = float(s.get("warn_c", 80))
        self.pause_c = float(s.get("pause_c", 85))
        self.resume_c = float(s.get("resume_c", 70))
        self.critical_c = float(s.get("critical_c", 90))
        self.critical_resume_c = float(s.get("critical_resume_c", 65))
        self.poll_s = float(s.get("poll_seconds", 5))
        self.cooldown_s = float(s.get("cooldown_between_tests_seconds", 10))
        self.max_continuous_s = float(s.get("max_continuous_minutes", 45)) * 60
        self.break_s = float(s.get("break_minutes", 5)) * 60
        # With no sensor the guard cannot see heat, so it rests longer, on the clock alone.
        self.blind_cooldown_s = float(s.get("no_sensor_cooldown_seconds", 30))
        self.blind_max_continuous_s = float(s.get("no_sensor_max_continuous_minutes", 30)) * 60
        self.blind_break_s = float(s.get("no_sensor_break_minutes", 10)) * 60
        self.max_thermal_retries = int(s.get("max_thermal_retries", 3))
        self.vram_warn_pct = float(s.get("vram_warn_percent", 95))
        self.gpus = s.get("gpu_indices") or None
        self.say = say
        self.enabled = enabled
        self.log_path = log_path
        self.backend, self.reader = detect_backend(s.get("backend", "auto")) if enabled else ("disabled", None)
        self.latest: Reading = Reading(ok=False, note="no reading yet")
        self.peak_c: float | None = None          # hottest reading since reset_peak()
        self.critical_hit = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._work_started: float | None = None
        self._last_warn = 0.0
        self._failures = 0

    @property
    def active(self) -> bool:
        return self.reader is not None

    # -- sensor + log
    def read(self) -> Reading:
        if not self.reader:
            return Reading(ok=False, note=self.backend)
        try:
            r = self.reader(self.gpus)
            self._failures = 0 if r.ok else self._failures + 1
        except Exception as e:  # a sensor hiccup must not crash the run
            r = Reading(ok=False, note=f"sensor error: {e}")
            self._failures += 1
        self.latest = r
        if r.ok and r.temp_c is not None:
            self.peak_c = r.temp_c if self.peak_c is None else max(self.peak_c, r.temp_c)
            if r.temp_c >= self.critical_c:
                self.critical_hit.set()
        self._log(r)
        return r

    def _log(self, r: Reading) -> None:
        if self.log_path is None:  # the control panel reads without logging
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        new = not self.log_path.exists()
        with open(self.log_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["time", "backend", "ok", "temp_c", "per_gpu", "power_w", "mem_used_mb", "mem_total_mb", "util_pct", "note"])
            w.writerow([datetime.now().isoformat(timespec="seconds"), self.backend, r.ok, r.temp_c,
                        " ".join(str(x) for x in r.per_gpu), r.power_w, r.mem_used_mb, r.mem_total_mb, r.util_pct, r.note])

    # -- background monitor during a generation
    def start_monitor(self) -> None:
        if not self.active or (self._thread and self._thread.is_alive()):
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="gpu-guard")
        self._thread.start()

    def stop_monitor(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self.poll_s + 5)

    def _loop(self) -> None:
        while not self._stop.is_set():
            r = self.read()
            if r.ok and r.temp_c is not None:
                now = time.monotonic()
                if self.warn_c <= r.temp_c < self.critical_c and now - self._last_warn > 60:
                    self.say(f"    [gpu] warning: {r.temp_c:.0f}°C (pause at {self.pause_c:.0f}, cut-off at {self.critical_c:.0f})")
                    self._last_warn = now
                if r.mem_used_mb and r.mem_total_mb and r.mem_used_mb / r.mem_total_mb * 100 >= self.vram_warn_pct \
                        and now - self._last_warn > 60:
                    self.say(f"    [gpu] VRAM {r.mem_used_mb:.0f}/{r.mem_total_mb:.0f} MB: near full, expect slowdowns")
                    self._last_warn = now
            self._stop.wait(self.poll_s)

    def reset_peak(self) -> None:
        self.peak_c = None
        self.critical_hit.clear()

    def abort_check(self) -> str | None:
        """Called by the streaming loop: a reason string cuts the generation off."""
        if self.active and self.critical_hit.is_set():
            return f"GPU reached {self.peak_c:.0f}°C (cut-off {self.critical_c:.0f}°C)"
        return None

    # -- waits between tests (never ends the run)
    def wait_until(self, target_c: float, reason: str) -> None:
        if not self.active:
            return
        t0 = time.monotonic()
        last_msg = 0.0
        while True:
            r = self.read()
            if r.ok and r.temp_c is not None and r.temp_c <= target_c:
                break
            if not r.ok and self._failures >= 3:
                self.say(f"    [gpu] sensor not answering ({r.note}); waiting {self.break_s:.0f}s instead")
                time.sleep(self.break_s)
                break
            now = time.monotonic()
            if now - last_msg >= 30:
                temp = f"{r.temp_c:.0f}°C" if r.ok and r.temp_c is not None else "unknown"
                self.say(f"    [gpu] cooling ({reason}): {temp}, waiting for <= {target_c:.0f}°C "
                         f"({int(now - t0)}s so far)")
                last_msg = now
            time.sleep(self.poll_s)
        self.critical_hit.clear()
        self._work_started = time.monotonic()  # cooling counts as a break

    def before_test(self, first: bool = False) -> None:
        """Gate each local test: forced break and cool-down (always, unless the guard is off), then a
        temperature pause (only with a sensor). With no sensor the rests are the longer no_sensor_* ones."""
        if not self.enabled:
            return
        cooldown, max_work, rest = ((self.cooldown_s, self.max_continuous_s, self.break_s) if self.active
                                    else (self.blind_cooldown_s, self.blind_max_continuous_s, self.blind_break_s))
        now = time.monotonic()
        if self._work_started is None:
            self._work_started = now
        if now - self._work_started >= max_work:
            self.say(f"    [rest] {max_work / 60:.0f} min of continuous work: {rest / 60:.0f} min break")
            time.sleep(rest)
            self._work_started = time.monotonic()
        elif not first and cooldown > 0:
            time.sleep(cooldown)
        if not self.active:
            return
        r = self.read()
        if r.ok and r.temp_c is not None and r.temp_c >= self.pause_c:
            self.wait_until(self.resume_c, f"{r.temp_c:.0f}°C >= pause {self.pause_c:.0f}°C")
        self.reset_peak()

    def after_critical(self) -> None:
        self.wait_until(self.critical_resume_c, f"hit cut-off {self.critical_c:.0f}°C")
        self.reset_peak()

    def describe(self) -> str:
        if not self.enabled:
            return "GPU guard disabled (--no-gpu-guard)"
        if not self.active:
            return (f"no GPU sensor found: resting on the clock instead, {self.blind_cooldown_s:.0f}s between tests and "
                    f"{self.blind_break_s / 60:.0f} min every {self.blind_max_continuous_s / 60:.0f} min")
        return (f"GPU guard on ({self.backend}): warn {self.warn_c:.0f}°C, pause {self.pause_c:.0f}→{self.resume_c:.0f}°C, "
                f"cut-off {self.critical_c:.0f}→{self.critical_resume_c:.0f}°C, cool-down {self.cooldown_s:.0f}s between tests")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "_tools" / "common.py").exists()) / "_tools"))
    from common import OUT_RUN_LOCAL, load_config
    cfg = load_config()
    g = GpuGuard(cfg["safety"], OUT_RUN_LOCAL / "_logs" / "gpu-watch.csv")
    print(g.describe())
    if not g.active:
        print("Install your GPU's tool (nvidia-smi / rocm-smi) or see stages/02_run/02_local/CONTEXT.md.")
        raise SystemExit(1)
    print("Ctrl+C to stop.")
    try:
        while True:
            r = g.read()
            extra = f"  {r.power_w:.0f} W" if r.power_w else ""
            if r.mem_used_mb and r.mem_total_mb:
                extra += f"  VRAM {r.mem_used_mb:.0f}/{r.mem_total_mb:.0f} MB"
            state = ("CUT-OFF" if r.temp_c >= g.critical_c else "PAUSE" if r.temp_c >= g.pause_c
                     else "warn" if r.temp_c >= g.warn_c else "ok") if r.ok else r.note
            print(f"{datetime.now():%H:%M:%S}  {r.temp_c}°C  {state}{extra}")
            time.sleep(g.poll_s)
    except KeyboardInterrupt:
        pass
