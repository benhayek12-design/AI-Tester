"""Stage 02, shared by both sub-stages: what each contestant is doing right now, for the control panel's Office.

    <sub-stage output>/_logs/live/<model>.json                    status now: waiting, resting, loading, reading,
                                                                  thinking, writing, between tests, done, error;
                                                                  rewritten at most twice a second
    <sub-stage output>/_logs/thinking/<model>/<category>/<test>.txt  the model's thinking for one answer

Plain .txt pages beside the run log, so scoring, links and answer files never see them. Nothing here may
break a run: every write is best-effort.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path

TAIL = 700                      # characters of thinking / answer kept in the live file (the notebook reads the rest)
_lock = threading.Lock()
_state: dict[str, dict] = {}
_out: dict = {"dir": None}
_last: dict[str, float] = {}
_tl = threading.local()
THINK_TAG = re.compile(r"<think>(.*?)(?:</think>|$)", re.S | re.I)


def start(output: Path, contestants: list[dict], tests: list, todo: dict[str, list]) -> None:
    """A sub-stage begins: every contestant in it gets a desk, waiting (or already done)."""
    _out["dir"] = output
    with _lock:
        _state.clear()
        for c in contestants:
            n = len(todo.get(c["slug"], []))
            _state[c["slug"]] = {"slug": c["slug"], "name": c["name"], "where": "local" if c["local"] else "cloud",
                                 "state": "waiting" if n else "done", "note": "" if n else "all tests already answered",
                                 "total": len(tests), "todo": n, "finished": 0, "active": {}, "last": None}
            _write(c["slug"], force=True)


def bind(test) -> None:
    """The current thread now works on this test: streamed pieces from it land on this test's page."""
    _tl.test = test.id


def set_state(slug: str, state: str, test=None, note: str = "") -> None:
    with _lock:
        st = _state.get(slug)
        if not st:
            return
        if test is not None:
            a = st["active"].setdefault(test.id, {"id": test.id, "title": test.title, "started": time.time(),
                                                  "thinking": "", "answer": "", "thinking_chars": 0, "answer_chars": 0})
            a["state"] = state
        st["state"], st["note"] = state, note
        _write(slug, force=True)


def listener(slug: str):
    """A provider listener: each streamed piece updates that model's live page for the current thread's test."""
    def on_piece(kind: str, piece: str) -> None:
        tid = getattr(_tl, "test", None)
        with _lock:
            st = _state.get(slug)
            a = st and st["active"].get(tid)
            if not a:
                return
            key = "thinking" if kind == "thinking" else "answer"
            a[key] = (a[key] + piece)[-TAIL:]
            a[key + "_chars"] += len(piece)
            a["state"] = st["state"] = "thinking" if key == "thinking" else "writing"
            _write(slug)
    return on_piece


def finish(slug: str, test, status: str, meta: dict) -> None:
    """One answer is saved: off the desk, onto the finished pile."""
    with _lock:
        st = _state.get(slug)
        if not st:
            return
        st["active"].pop(test.id, None)
        st["finished"] += 1
        st["last"] = {"test": test.id, "title": test.title, "status": status, "seconds": meta.get("seconds"),
                      "tokens_per_s": meta.get("tokens_per_s")}
        if not st["active"]:
            st["state"], st["note"] = "between", ""
        _write(slug, force=True)


def done(slug: str, state: str = "done", note: str = "") -> None:
    with _lock:
        st = _state.get(slug)
        if not st:
            return
        st["active"].clear()
        st["state"], st["note"] = state, note
        _write(slug, force=True)


def split_thinking(text: str, reasoning: str = "") -> tuple[str, str]:
    """(thinking, answer). Thinking sent apart wins; otherwise <think>...</think> blocks inside the answer."""
    if reasoning.strip():
        return reasoning.strip(), text
    found = THINK_TAG.findall(text or "")
    if not found:
        return "", text
    return "\n\n".join(f.strip() for f in found), THINK_TAG.sub("", text).strip()


def save_thinking(output: Path, spec: dict, test, text: str, reasoning: str) -> None:
    """Write (or clear, on a rerun without thinking) the thinking page for one answer."""
    path = output / "_logs" / "thinking" / spec["slug"] / test.category / f"{test.slug}.txt"
    thinking, _ = split_thinking(text, reasoning)
    try:
        if thinking:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(thinking + "\n", encoding="utf-8")
        elif path.exists():
            path.unlink()
    except OSError:
        pass


def _write(slug: str, force: bool = False) -> None:
    """Called with the lock held. Atomic replace; a reader holding the file open just skips one update."""
    out = _out["dir"]
    now = time.time()
    if out is None or (not force and now - _last.get(slug, 0) < 0.5):
        return
    _last[slug] = now
    st = _state[slug]
    st["updated"] = now
    try:
        d = out / "_logs" / "live"
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"{slug}.json.tmp"
        tmp.write_text(json.dumps(st), encoding="utf-8")
        os.replace(tmp, d / f"{slug}.json")
    except OSError:
        pass
