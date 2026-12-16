#!/usr/bin/env python3
"""The control panel: a small web page, on your own computer only, that runs and watches the competition.

    python _tools/control_panel.py            opens http://127.0.0.1:8765 in your browser
    python _tools/control_panel.py --port 9000 --no-browser

It only listens on 127.0.0.1 (other computers cannot reach it), and every action needs a secret
token that is baked into the page when it loads, so other websites cannot drive it either.
Everything it does, you can also do from the command line: it runs the same scripts.
Standard library + PyYAML only. Stop it with Ctrl+C.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from common import (OUT_CONTESTANTS, OUT_JUDGE, OUT_LEADERBOARD, OUT_RUN_CLOUD, OUT_RUN_LOCAL, ROOT,  # noqa: E402
                    SAFETY_FILE, SHARED, STAGES, SUITES, all_specs, current_suite, answer_files, final_score_file, find_answer, list_tests,
                    load_config, load_dotenv, read_frontmatter, read_response, slugify, write_frontmatter)

import yaml  # noqa: E402  (after common, which explains how to install it if it is missing)

TOKEN = secrets.token_urlsafe(24)
PAGE = HERE / "control_panel.html"
CONFIG_FILES = {"models": SHARED / "models.yaml", "competition": SHARED / "competition.yaml",
                "safety": SAFETY_FILE}
KEY_NAMES = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "LM_API_TOKEN"]
STAGE_NAMES = ["contestants", "run", "score", "review", "leaderboard"]
RUN_FLAGS = {"dry_run": "--dry-run", "rerun": "--rerun", "retry_errors": "--retry-errors", "rescore": "--rescore",
             "no_judge": "--no-judge", "no_ping": "--no-ping", "no_gpu_guard": "--no-gpu-guard",
             "keep_going": "--keep-going"}
VIEWABLE = {".md", ".yaml", ".yml", ".csv", ".txt", ".py"}

# Scripts shown on the Tools tab. `kind` says how the panel starts it (None: command line only).
SCRIPTS = [
    {"file": "_tools/run_all.py", "title": "Run the competition", "kind": "run_all",
     "what": "Runs the five stages in order: check contestants, ask every test (cloud, then local), score (scripts, "
             "then the judge), queue a review sample, build the leaderboard. Stops at a failed check. "
             "Safe to stop and start again.",
     "cmd": "python _tools/run_all.py"},
    {"file": "_tools/selftest.py", "title": "Selftest", "kind": "selftest",
     "what": "Checks the whole pipeline with fake models and a fake overheating GPU, in a temporary copy. "
             "No keys, no GPU, nothing of yours is touched. Run it after editing tests.",
     "cmd": "python _tools/selftest.py"},
    {"file": "stages/02_run/02_local/tools/gpu_guard.py", "title": "GPU monitor", "kind": None,
     "what": "Shows live GPU temperature, power and VRAM. The panel's top bar shows the same reading.",
     "cmd": "python stages/02_run/02_local/tools/gpu_guard.py"},
    {"file": "_tools/archive_run.py", "title": "Archive this round", "kind": "archive",
     "what": "Moves every stage's output into a round record, _archive/<date>-<name>/, and lists it in _archive/_index.md. "
             "The next round starts empty. Deletes nothing.",
     "cmd": 'python _tools/archive_run.py "round 1"'},
    {"file": "stages/05_leaderboard/tools/report.py", "title": "Report", "kind": "report",
     "what": "Builds the visual report (charts, headline numbers, no long text) from the latest results. "
             "Stage 05 builds it automatically; the Results tab's Report button opens it.",
     "cmd": "python stages/05_leaderboard/tools/report.py"},
    {"file": "_tools/links.py", "title": "Check links", "kind": "links",
     "what": "Checks that every link and every input path in the CONTEXT.md files still points at something.",
     "cmd": "python -I _tools/links.py"},
    {"file": "_tools/control_panel.py", "title": "Control panel", "kind": None,
     "what": "This page. Runs the same scripts as the command line.", "cmd": "python _tools/control_panel.py"},
]


# ---------------------------------------------------------------- the one running job

class Job:
    def __init__(self):
        self.lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.lines: list[str] = []
        self.title = ""
        self.cmd: list[str] = []
        self.started = 0.0
        self.ended = 0.0
        self.code: int | None = None
        self.serial = 0

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, title: str, script: str, args: list[str]) -> None:
        with self.lock:
            if self.running:
                raise RuntimeError(f"'{self.title}' is still running: stop it or wait")
            cmd = [sys.executable, "-u", str(ROOT / script), *args]
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
            flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
            self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding="utf-8", errors="replace", env=env, creationflags=flags)
            self.serial += 1
            self.lines = [f"$ python {script} {' '.join(args)}".rstrip()]
            self.title, self.cmd, self.started, self.code, self.ended = title, cmd, time.time(), None, 0.0
            threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc):
        for line in proc.stdout:
            self.lines.append(line.rstrip("\n"))
            if len(self.lines) > 20000:
                del self.lines[1:5000]
        proc.wait()
        self.code, self.ended = proc.returncode, time.time()
        self.lines.append(f"[finished with exit code {proc.returncode}]")

    def stop(self) -> bool:
        if not self.running:
            return False
        self.lines.append("[stopping: finished answers are kept; run again to continue]")
        try:
            if os.name == "nt":
                self.proc.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                self.proc.send_signal(signal.SIGINT)
        except Exception:
            self.proc.terminate()

        def hard_stop(p=self.proc):
            time.sleep(10)
            if p.poll() is None:
                p.kill()
        threading.Thread(target=hard_stop, daemon=True).start()
        return True

    def state(self, since: int = 0) -> dict:
        since = max(0, min(since, len(self.lines)))
        return {"serial": self.serial, "running": self.running, "title": self.title, "code": self.code,
                "started": self.started, "ended": self.ended, "lines": self.lines[since:], "next": len(self.lines)}


JOB = Job()
_gpu = {"guard": None}


# ---------------------------------------------------------------- data for the page

def _one_check(folder: Path) -> dict:
    """State of one stage or sub-stage folder, from its output/ and check.md."""
    out = folder / "output"
    check = out / "check.md"
    files = [p for p in out.rglob("*") if p.is_file() and p.name != ".gitkeep"] if out.exists() else []
    if check.exists():
        text = check.read_text(encoding="utf-8").strip().splitlines()
        first = text[0] if text else ""
        state = "pass" if first == "pass" else "fail"
        detail = first[6:] if state == "fail" else next((l for l in text[1:] if l.strip()), "")
    else:
        state, detail = ("done" if files else "not run"), ""
    return {"state": state, "detail": detail, "files": len(files), "check": (check.relative_to(ROOT)).as_posix()}


def stage_status() -> list[dict]:
    """One entry per stage. A stage with sub-stages (02, 03) shows the first one that failed, else the last."""
    out = []
    for i, name in enumerate(STAGE_NAMES, 1):
        folder = next(STAGES.glob(f"{i:02d}_*"))
        subs = sorted(d for d in folder.iterdir() if d.is_dir() and d.name[:2].isdigit())
        parts = [_one_check(d) for d in subs] if subs else [_one_check(folder)]
        shown = next((p for p in parts if p["state"] == "fail"), None)
        if shown is None:
            done = [p for p in parts if p["state"] != "not run"]
            shown = parts[-1] if len(done) == len(parts) else (done[-1] if done else parts[0])
            if done and len(done) < len(parts):
                shown = {**shown, "state": "done"}
        out.append({"key": name, "folder": folder.name, "state": shown["state"], "detail": shown["detail"],
                    "files": sum(p["files"] for p in parts), "check": shown["check"],
                    "contract": f"stages/{folder.name}/CONTEXT.md"})
    return out


def contestants() -> list[dict]:
    roster = STAGES / "01_contestants" / "output" / "contestants.md"
    ready = set((read_frontmatter(roster)[0].get("ready") or []) if roster.exists() else [])
    rows = []
    for s in all_specs():
        answered = len(answer_files(s["slug"]))
        rows.append({"slug": s["slug"], "name": s["name"], "provider": s.get("provider"), "model": s.get("model"),
                     "local": s["local"], "enabled": s.get("enabled", True) is not False, "ready": s["slug"] in ready,
                     "answered": answered, "context": s.get("context", "auto") if s["local"] else None,
                     "max_context": s.get("max_context")})
    return rows


def overview() -> dict:
    tests = list_tests()
    cats: dict = {}
    for t in tests:
        cats.setdefault(t.category, []).append({"id": t.id, "title": t.title, "difficulty": t.meta.get("difficulty", ""),
                                                "methods": [s["method"] for s in t.meta.get("scoring", [])]})
    cfg = load_config()
    return {"stages": stage_status(), "contestants": contestants(), "categories": cats, "n_tests": len(tests),
            "judge": cfg.get("judge", {}), "job": JOB.state(10 ** 9), "scripts": SCRIPTS,
            "has_leaderboard": (OUT_LEADERBOARD / "leaderboard.md").exists(),
            "suite": current_suite(), "suites": {k: len(list_tests(suite=k)) for k, d in SUITES.items() if d.is_dir()}}


def _probe(url: str, timeout=2.0):
    from providers import ProviderError, request_json
    try:
        return request_json("GET", url, timeout=timeout)
    except (ProviderError, ValueError):
        return None


def connections() -> dict:
    import shutil
    load_dotenv()
    lm = _probe("http://localhost:1234/api/v1/models")
    lm_models = [{"key": m.get("key"), "name": m.get("display_name") or m.get("key"), "max_context": m.get("max_context_length"),
                  "size_gb": round((m.get("size_bytes") or 0) / 1e9, 1), "params": m.get("params_string")}
                 for m in (lm or {}).get("models", []) if m.get("type") == "llm"]
    if lm is None:  # older LM Studio: OpenAI-compatible list only
        old = _probe("http://localhost:1234/v1/models")
        lm_models = [{"key": m.get("id"), "name": m.get("id"), "old": True} for m in (old or {}).get("data", [])]
        lm = old
    ol = _probe("http://localhost:11434/api/tags")
    ol_models = [{"key": m.get("name"), "name": m.get("name"), "size_gb": round((m.get("size") or 0) / 1e9, 1)}
                 for m in (ol or {}).get("models", [])]
    have = {(c["provider"], c["model"]) for c in contestants()}
    for m in lm_models:
        m["added"] = ("lmstudio", m["key"]) in have
    for m in ol_models:
        m["added"] = ("ollama", m["key"]) in have
    guard = _gpu_guard()
    return {"keys": {k: bool(os.environ.get(k)) for k in KEY_NAMES},
            "claude_cli": shutil.which("claude") or "",
            "codex_cli": shutil.which("codex") or "",
            "lmstudio": {"up": lm is not None, "models": lm_models, "rest_v1": bool(lm_models) and not lm_models[0].get("old")},
            "ollama": {"up": ol is not None, "models": ol_models},
            "gpu": {"backend": guard.backend, "active": guard.active}}


def _gpu_guard():
    if _gpu["guard"] is None:
        from gpu_guard import GpuGuard
        _gpu["guard"] = GpuGuard(load_config().get("safety", {}), None)
    return _gpu["guard"]


def gpu_reading() -> dict:
    g = _gpu_guard()
    r = g.read() if g.active else None
    return {"backend": g.backend, "active": g.active, "ok": bool(r and r.ok),
            "temp_c": r.temp_c if r else None, "power_w": r.power_w if r else None,
            "mem_used_mb": r.mem_used_mb if r else None, "mem_total_mb": r.mem_total_mb if r else None,
            "note": r.note if r else "", "warn_c": g.warn_c, "pause_c": g.pause_c, "critical_c": g.critical_c}


def review_items() -> list[dict]:
    items = []
    for p in sorted(OUT_JUDGE.glob("*/*/*.md")):
        meta, _ = read_frontmatter(p)
        if meta.get("review") != "queued":
            continue
        answer = find_answer(meta.get("model_slug", ""), meta.get("test", ""))
        text = read_response(answer)[1] if answer else ""
        j = meta.get("judge") or {}
        items.append({"path": p.relative_to(ROOT).as_posix(), "model": meta.get("model"), "test": meta.get("test"),
                      "score": meta.get("score"), "human_score": meta.get("human_score"),
                      "human_note": meta.get("human_note") or "", "reason": meta.get("review_reason", ""),
                      "judge_summary": j.get("summary", ""), "criteria": j.get("criteria", {}),
                      "reasons": j.get("reasons", {}), "answer": text[:60000]})
    return items


# ---------------------------------------------------------------- the office: what each model is doing

def _live() -> dict:
    """Each model's live status file from stage 02 (cloud and local); the newest wins."""
    out: dict = {}
    for d in (OUT_RUN_CLOUD, OUT_RUN_LOCAL):
        for f in (d / "_logs" / "live").glob("*.json"):
            try:
                st = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if st.get("updated", 0) >= out.get(f.stem, {}).get("updated", 0):
                out[f.stem] = st
    return out


def office() -> dict:
    roster = OUT_CONTESTANTS / "contestants.md"
    rmeta = read_frontmatter(roster)[0] if roster.exists() else {}
    excluded = {e.get("slug"): e.get("reason", "") for e in rmeta.get("excluded") or []}
    ready = set(rmeta.get("ready") or [])
    live, n_tests, running = _live(), len(list_tests()), JOB.running
    desks = []
    for s in all_specs():
        lv = live.get(s["slug"])
        if s.get("enabled", True) is False and not lv:
            continue
        desks.append({"slug": s["slug"], "name": s["name"], "provider": s.get("provider"), "local": s["local"],
                      "answered": len(answer_files(s["slug"])), "total": n_tests,
                      "roster": "ready" if s["slug"] in ready else ("excluded" if s["slug"] in excluded else ""),
                      "excluded": excluded.get(s["slug"], ""), "live": lv,
                      "stale": bool(lv and not running and lv.get("state") not in ("done", "skipped", "waiting"))})
    return {"desks": desks, "running": running, "now": time.time()}


def book(slug: str) -> dict:
    """A model's notebook: one page per answered test (its thinking and its answer), plus the page it is writing now."""
    if not re.fullmatch(r"[\w.-]{1,120}", slug or ""):
        raise ValueError("unknown model")
    from office import split_thinking
    titles = {t.id: t.title for t in list_tests()}
    pages = []
    for p in answer_files(slug):
        meta, text = read_response(p)
        thought_file = p.parents[2] / "_logs" / "thinking" / slug / p.parent.name / (p.stem + ".txt")
        reasoning = thought_file.read_text(encoding="utf-8") if thought_file.exists() else ""
        thinking, answer = split_thinking(text, reasoning)
        tid = meta.get("test") or f"{p.parent.name}/{p.stem}"
        sm, _ = final_score_file(slug, tid)
        pages.append({"test": tid, "title": titles.get(tid, tid), "status": meta.get("status"),
                      "seconds": meta.get("seconds"), "tokens_per_s": meta.get("tokens_per_s"),
                      "finished": meta.get("finished") or "", "error": meta.get("error", ""),
                      "thinking": thinking[-40000:], "answer": answer[:40000],
                      "score": sm.get("score") if sm.get("status") == "scored" else None,
                      "human_score": sm.get("human_score"), "score_status": sm.get("status", "not scored")})
    pages.sort(key=lambda x: x["finished"])
    spec = next((s for s in all_specs() if s["slug"] == slug), {"name": slug})
    return {"slug": slug, "name": spec.get("name", slug), "pages": pages, "live": _live().get(slug),
            "running": JOB.running}


# ---------------------------------------------------------------- edits

def safe_path(rel: str) -> Path:
    p = (ROOT / rel).resolve()
    if ROOT.resolve() not in p.parents and p != ROOT.resolve():
        raise ValueError("outside the workspace")
    if p.name == ".env" or p.suffix not in VIEWABLE:
        raise ValueError("that file type is not shown here")
    return p


def save_config(name: str, text: str) -> None:
    path = CONFIG_FILES[name]
    data = yaml.safe_load(text)  # raises on bad YAML: nothing is written
    if name == "models" and not isinstance((data or {}).get("contestants"), list):
        raise ValueError("models.yaml needs a `contestants:` list")
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def _entry_blocks(lines: list[str]) -> list[tuple[int, int]]:
    """Line ranges of each `- name:` entry under `contestants:` in models.yaml (comments kept)."""
    first = next((l for l in lines if re.match(r"^\s*- name:", l)), "  - ")
    indent = re.match(r"^(\s*)- ", first).group(1)
    starts = [i for i, l in enumerate(lines) if l.startswith(indent + "- ") and not l[len(indent):].startswith("- #")]
    blocks = []
    for n, s in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        while end > s + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
            end -= 1
        blocks.append((s, end))
    return blocks


def set_enabled(slug: str, enabled: bool) -> None:
    specs = all_specs()
    idx = next((i for i, s in enumerate(specs) if s["slug"] == slug), None)
    if idx is None:
        raise ValueError(f"no contestant '{slug}'")
    path = CONFIG_FILES["models"]
    lines = path.read_text(encoding="utf-8").splitlines()
    s, e = _entry_blocks(lines)[idx]
    value = "true" if enabled else "false"
    for i in range(s, e):
        m = re.match(r"^(\s*)enabled:\s*\S+(.*)$", lines[i])
        if m:
            lines[i] = f"{m.group(1)}enabled: {value}{m.group(2)}"
            break
    else:
        indent = re.match(r"^(\s*)- ", lines[s]).group(1) + "  "
        lines.insert(e, f"{indent}enabled: {value}")
    save_config("models", "\n".join(lines) + "\n")


def add_model(provider: str, model: str, name: str) -> None:
    if provider not in ("lmstudio", "ollama", "claude_code", "codex"):
        raise ValueError("only local models and subscription models are added here; edit models.yaml for others")
    if not re.fullmatch(r"[\w./:@+-]{1,200}", model):
        raise ValueError("unexpected characters in the model id")
    name = re.sub(r"[\r\n]", " ", name or model).strip()[:80]
    path = CONFIG_FILES["models"]
    text = path.read_text(encoding="utf-8").rstrip("\n") + "\n"
    if provider == "codex":
        block = (f"\n  - name: {json.dumps(name)}\n    provider: codex                # your ChatGPT subscription, via Codex CLI\n"
                 f"    model: {json.dumps(model or 'default')}   # default = Codex's default model\n    enabled: true\n")
    elif provider == "claude_code":
        block = (f"\n  - name: {json.dumps(name)}\n    provider: claude_code          # your Claude subscription, via Claude Code\n"
                 f"    model: {json.dumps(model)}\n    effort: high\n    enabled: true\n")
    else:
        block = (f"\n  - name: {json.dumps(name)}\n    provider: {provider}\n    model: {json.dumps(model)}\n"
                 f"    context: auto               # sized for each test automatically\n"
                 f"    # max_context: 65536        # optional cap if your VRAM runs out\n    enabled: true\n")
    save_config("models", text + block)


def set_suite(suite: str) -> None:
    """The round's test suite, as `suite:` in competition.yaml (comments kept)."""
    if suite not in SUITES or not SUITES[suite].is_dir():
        raise ValueError("unknown test suite")
    path = CONFIG_FILES["competition"]
    text = path.read_text(encoding="utf-8")
    if re.search(r"(?m)^suite:", text):
        text = re.sub(r"(?m)^suite:[^\n#]*", f"suite: {suite}           ", text, count=1)
    else:
        text = text.rstrip("\n") + ("\n\n# The round's test suite: 1 (tests/) or 2 (tests-2/: harder, plus benchmark samples).\n"
                                    f"# Archive the round before switching, so the suites' scores never mix.\nsuite: {suite}\n")
    save_config("competition", text)


def set_judge_provider(provider: str) -> None:
    """Switch the judge between the API (anthropic) and the subscription (claude_code); comments kept."""
    if provider not in ("anthropic", "claude_code"):
        raise ValueError("the judge runs on Claude: anthropic (API) or claude_code (subscription)")
    path = CONFIG_FILES["competition"]
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("judge:"))
    for i in range(start + 1, len(lines)):
        if lines[i] and not lines[i].startswith((" ", "#")):
            raise ValueError("no provider line under judge: in competition.yaml")
        m = re.match(r"^(\s+)provider:\s*\S+(.*)$", lines[i])
        if m:
            lines[i] = f"{m.group(1)}provider: {provider}{m.group(2)}"
            break
    save_config("competition", "\n".join(lines) + "\n")


def set_env_key(key: str, value: str) -> None:
    if key not in KEY_NAMES:
        raise ValueError("unknown key name")
    value = value.strip()
    if re.search(r"[\r\n]", value):
        raise ValueError("a key cannot contain line breaks")
    path = ROOT / ".env"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    lines = [l for l in lines if not re.match(rf"^\s*(export\s+)?{key}\s*=", l)]
    if value:
        lines.append(f"{key}={value}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if value:
        os.environ[key] = value
    else:
        os.environ.pop(key, None)


def save_review(rel: str, human_score, note: str) -> None:
    p = (ROOT / rel).resolve()
    if OUT_JUDGE.resolve() not in p.parents or p.suffix != ".md":
        raise ValueError("not a judge score file")
    meta, body = read_frontmatter(p)
    if human_score in ("", None):
        meta["human_score"] = None
    else:
        v = float(human_score)
        if not 0 <= v <= 10:
            raise ValueError("score must be 0-10")
        meta["human_score"] = int(v) if v.is_integer() else v
    meta["human_note"] = (note or "").strip()
    write_frontmatter(p, meta, body)


def start_job(kind: str, opts: dict) -> None:
    if kind == "run_all":
        args = []
        stages = [s for s in opts.get("stages") or [] if s in STAGE_NAMES]
        if stages and len(stages) < len(STAGE_NAMES):
            args += ["--stage", ",".join(stages)]
        for key in ("models", "category", "tests"):
            val = opts.get(key)
            if isinstance(val, list):
                val = ",".join(val)
            if val:
                if not re.fullmatch(r"[\w./,:@+ -]{1,2000}", val):
                    raise ValueError(f"unexpected characters in {key}")
                args += [f"--{key}", val]
        if opts.get("cloud_workers"):
            args += ["--cloud-workers", str(int(opts["cloud_workers"]))]
        args += [flag for k, flag in RUN_FLAGS.items() if opts.get(k)]
        what = [", ".join(stages) if stages and len(stages) < 5 else "all steps"]
        for key in ("category", "models"):
            val = opts.get(key)
            if val:
                what.append(", ".join(val) if isinstance(val, list) else str(val))
        if opts.get("dry_run"):
            what.append("dry run")
        title = "Run: " + " · ".join(what)
        JOB.start(title, "_tools/run_all.py", args)
    elif kind == "selftest":
        JOB.start("Selftest", "_tools/selftest.py", [])
    elif kind == "links":
        JOB.start("Check links", "_tools/links.py", [])
    elif kind == "archive":
        name = re.sub(r"[^\w -]", "", opts.get("name") or "round")[:60] or "round"
        JOB.start(f"Archive '{name}'", "_tools/archive_run.py", [name])
    else:
        raise ValueError(f"unknown job '{kind}'")


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "AITesterPanel"

    def log_message(self, *a):
        pass

    def _send(self, code: int, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else (json.dumps(body, default=str).encode() if ctype == "application/json"
                                                      else str(body).encode())
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "json" in ctype or "text" in ctype else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def _allowed(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self._send(403, {"error": "the control panel only answers on 127.0.0.1"})
            return False
        if self.path.startswith("/api/") and not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            self._send(403, {"error": "missing or wrong token: reload the page"})
            return False
        return True

    def do_GET(self):
        if not self._allowed():
            return
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        try:
            if url.path == "/":
                html = PAGE.read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
                return self._send(200, html.encode(), "text/html")
            if url.path == "/report":
                import report
                path = report.build()
                return self._send(200, path.read_bytes(), "text/html")
            if url.path == "/api/overview":
                return self._send(200, overview())
            if url.path == "/api/connections":
                return self._send(200, connections())
            if url.path == "/api/gpu":
                return self._send(200, gpu_reading())
            if url.path == "/api/job":
                return self._send(200, JOB.state(int(q.get("since", 0))))
            if url.path == "/api/review":
                return self._send(200, review_items())
            if url.path == "/api/office":
                return self._send(200, office())
            if url.path == "/api/book":
                return self._send(200, book(q.get("slug", "")))
            if url.path == "/api/file":
                p = safe_path(q.get("path", ""))
                if not p.exists():
                    return self._send(404, {"error": f"{q.get('path')} does not exist yet"})
                return self._send(200, {"path": p.relative_to(ROOT).as_posix(), "text": p.read_text(encoding="utf-8")})
            if url.path == "/api/config":
                return self._send(200, {"text": CONFIG_FILES[q["name"]].read_text(encoding="utf-8")})
            return self._send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        if not self._allowed():
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
            path = urllib.parse.urlparse(self.path).path
            if path == "/api/job/start":
                start_job(body.get("kind", ""), body.get("options") or {})
            elif path == "/api/job/stop":
                JOB.stop()
            elif path == "/api/config":
                save_config(body["name"], body["text"])
            elif path == "/api/models/enable":
                set_enabled(body["slug"], bool(body["enabled"]))
            elif path == "/api/models/add":
                add_model(body["provider"], body["model"], body.get("name", ""))
            elif path == "/api/suite":
                set_suite(str(body.get("suite", "")))
            elif path == "/api/judge":
                set_judge_provider(body["provider"])
            elif path == "/api/env":
                set_env_key(body["key"], body.get("value", ""))
            elif path == "/api/review":
                save_review(body["path"], body.get("human_score"), body.get("human_note", ""))
            else:
                return self._send(404, {"error": "not found"})
            return self._send(200, {"ok": True})
        except Exception as e:  # noqa: BLE001
            return self._send(400, {"error": f"{e}"})


def main():
    ap = argparse.ArgumentParser(description="AI-Tester control panel")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    load_dotenv()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"AI-Tester control panel: {url}\nLeave this window open while you use it. Ctrl+C to quit.")
    if not a.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nControl panel closed." + (" A job was still running; it keeps going on its own." if JOB.running else ""))


if __name__ == "__main__":
    main()
