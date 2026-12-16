"""Stage 02, shared by both sub-stages: ask one contestant one test and save the answer as its own file.

    stages/02_run/01_cloud/output/<model>/<category>/<test>.md     cloud contestants (run_cloud.py)
    stages/02_run/02_local/output/<model>/<category>/<test>.md     local contestants (run_local.py)

A finished answer is never asked again, so a stopped run picks up where it left off.
"""
from __future__ import annotations

import copy
import threading
import time
from datetime import datetime
from pathlib import Path

from common import (FINAL_STATUSES, OUT_RUN_CLOUD, OUT_RUN_LOCAL, RETRY_STATUSES, RUN_DIR, list_tests, read_frontmatter,
                    ready_contestants, response_path, select, sha, write_check, write_frontmatter)
from providers import ChatResult, GenerationTimeout, MockProvider, NotEnoughMemory, ProviderError, ThermalAbort
import context_window
import office
import toolsim

SYSTEM_PROMPT_FILE = RUN_DIR / "references" / "contestant-system-prompt.md"
_print_lock = threading.Lock()
_log = {"dir": None}


def set_log_dir(folder: Path) -> Path:
    """Each sub-stage keeps its own run log in <its output>/_logs/."""
    _log["dir"] = folder / "_logs"
    return _log["dir"]


def say(msg: str) -> None:
    with _print_lock:
        print(msg, flush=True)
        if _log["dir"] is None:
            return
        _log["dir"].mkdir(parents=True, exist_ok=True)
        with open(_log["dir"] / "run-log.md", "a", encoding="utf-8") as f:
            f.write(f"- {datetime.now():%Y-%m-%d %H:%M:%S} {msg.strip()}\n")


def system_prompt() -> str:
    return SYSTEM_PROMPT_FILE.read_text(encoding="utf-8").split("\n## Prompt\n", 1)[-1].strip()


def plan(args, local: bool) -> tuple[list[dict], list]:
    """The ready contestants of one kind (cloud or local) after --models, and the tests after --category/--tests."""
    contestants = [c for c in select(ready_contestants(), args.models) if c["local"] == local]
    tests = list_tests(args.category.split(",") if args.category else None, args.tests.split(",") if args.tests else None)
    return contestants, tests


def needs_run(path, args) -> bool:
    if not path.exists() or args.rerun:
        return True
    meta, _ = read_frontmatter(path)
    status = meta.get("status")
    if status in RETRY_STATUSES:
        return True
    if args.retry_errors and status in ("error", "timeout"):
        return True
    return status not in FINAL_STATUSES


def max_tokens_for(spec, test, cfg) -> int:
    d = cfg.get("contestant_defaults", {})
    return max(int(spec.get("max_tokens", d.get("max_tokens", 16000))), int(test.meta.get("max_tokens", 0)))


def context_need(spec, test, system, cfg) -> int:
    return context_window.needed(test.prompt, system, max_tokens_for(spec, test, cfg), cfg, bool(test.meta.get("tools")))


def ask(provider, spec, test, system, cfg, abort_check, local) -> tuple[ChatResult, str, list]:
    """One full attempt at a test: a single answer, or a tool-use conversation."""
    d = cfg.get("contestant_defaults", {})
    max_tokens = max_tokens_for(spec, test, cfg)
    if local:
        office.set_state(spec["slug"], "loading", test)
    facts = provider.ensure_context(context_need(spec, test, system, cfg), cfg) if local else {}
    office.set_state(spec["slug"], "reading", test)
    timeout = float(test.meta.get("timeout_seconds", d.get("timeout_seconds", 600)))
    if local:
        timeout *= float(d.get("local_timeout_multiplier", 3))
    if isinstance(provider, MockProvider):
        provider = copy.copy(provider)  # per-call copy: cloud answers run in parallel threads
        provider.reference = test.reference
        provider.tool_script = test.reference.split("\n~~~next~~~\n") if test.meta.get("tools") else []
    tools = test.meta.get("tools")
    if not tools:
        r = provider.chat([{"role": "user", "content": test.prompt}], system, max_tokens=max_tokens,
                          timeout_s=timeout, abort_check=abort_check)
        r.extra.update(facts)
        return r, r.text, []
    # Tool-use conversation: the model calls simulated tools until it gives a FINAL ANSWER.
    messages = [{"role": "user", "content": test.prompt + "\n\n" + toolsim.protocol_text(tools)}]
    transcript, calls, thoughts = [], [], []
    total = ChatResult()
    for _turn in range(int(test.meta.get("max_turns", 8))):
        r = provider.chat(messages, system, max_tokens=max_tokens, timeout_s=timeout, abort_check=abort_check)
        total.seconds += r.seconds
        total.ttft_s = total.ttft_s if total.ttft_s is not None else r.ttft_s
        total.input_tokens = (total.input_tokens or 0) + (r.input_tokens or 0)
        total.output_tokens = (total.output_tokens or 0) + (r.output_tokens or 0)
        total.refused = total.refused or r.refused
        total.finish_reason = r.finish_reason
        if r.reasoning.strip():
            thoughts.append(f"--- turn {_turn + 1} ---\n{r.reasoning.strip()}")
        transcript.append(f"**model:**\n\n{r.text.strip()}\n")
        call = toolsim.parse_call(r.text)
        if call is None or "FINAL ANSWER" in r.text.upper() or r.refused:
            break
        result = toolsim.run_tool(call, test)
        calls.append({"tool": call["tool"], "input": call["input"], "result": result, "clean": call["clean"]})
        transcript.append(f"**tool ({call['tool']}):** TOOL RESULT: {result}\n")
        messages += [{"role": "assistant", "content": r.text}, {"role": "user", "content": f"TOOL RESULT: {result}"}]
    gen = total.seconds - (total.ttft_s or 0)
    total.tokens_per_s = total.output_tokens / gen if total.output_tokens and gen > 0.05 else None
    total.text = "\n".join(transcript)
    total.reasoning = "\n\n".join(thoughts)
    total.extra.update(facts)
    return total, total.text, calls


def run_one(spec, provider, test, system, cfg, guard, args) -> str:
    """Ask, retry on provider errors, and (local only) let the GPU guard cut off and retry. Writes the answer file."""
    local = spec["local"]
    path = response_path(spec["slug"], test, local)
    meta = {"model": spec["name"], "model_slug": spec["slug"], "provider": spec["provider"], "model_id": spec["model"],
            "local": local, "test": test.id, "prompt_sha": sha(test.prompt),
            "started": datetime.now().isoformat(timespec="seconds")}
    thermal_retries = 0
    errors = 0
    text, calls, res = "", [], None
    office.bind(test)
    provider.listener = office.listener(spec["slug"])
    while True:
        if guard and local:
            office.set_state(spec["slug"], "resting", test)
            guard.before_test()
            guard.start_monitor()
        try:
            res, text, calls = ask(provider, spec, test, system, cfg, guard.abort_check if (guard and local) else None, local)
            status = "refused" if res.refused else "ok"
            break
        except ThermalAbort as e:
            thermal_retries += 1
            say(f"    [gpu] cut off {spec['slug']} on {test.id}: {e}. Cooling, then retrying "
                f"({thermal_retries}/{guard.max_thermal_retries})")
            if guard:
                guard.after_critical()
            if thermal_retries >= (guard.max_thermal_retries if guard else 0):
                status, meta["error"] = "thermal-skipped", str(e)
                break
        except GenerationTimeout as e:
            status, meta["error"] = "timeout", str(e)
            break
        except NotEnoughMemory as e:  # waiting will not free memory: record it and move on
            status, meta["error"] = "error", str(e)
            say(f"    {spec['slug']} on {test.id}: {e}")
            break
        except ProviderError as e:
            errors += 1
            if errors > int(cfg.get("contestant_defaults", {}).get("error_retries", 2)):
                status, meta["error"] = "error", str(e)[:1000]
                break
            wait = 10 * errors
            say(f"    {spec['slug']} on {test.id}: {str(e)[:160]} (retrying in {wait}s)")
            time.sleep(wait)
        finally:
            if guard and local:
                guard.stop_monitor()
    meta["status"] = status
    meta["finished"] = datetime.now().isoformat(timespec="seconds")
    if res:
        meta.update({"seconds": round(res.seconds, 2), "ttft_s": round(res.ttft_s, 2) if res.ttft_s is not None else None,
                     "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
                     "tokens_per_s": round(res.tokens_per_s, 1) if res.tokens_per_s else None,
                     "finish_reason": res.finish_reason})
        meta.update({k: v for k, v in res.extra.items()})
    if thermal_retries:
        meta["thermal_retries"] = thermal_retries
    if guard and local and guard.peak_c is not None:
        meta["gpu_peak_c"] = guard.peak_c
    if calls:
        meta["tool_calls"] = calls
    write_frontmatter(path, meta, f"# {test.id} - answer from {spec['name']}\n\n{text}\n")
    office.save_thinking(OUT_RUN_LOCAL if local else OUT_RUN_CLOUD, spec, test, text, res.reasoning if res else "")
    office.finish(spec["slug"], test, status, meta)
    speed = f", {meta['tokens_per_s']} tok/s" if meta.get("tokens_per_s") else ""
    gpu = f", GPU peak {meta['gpu_peak_c']:.0f}°C" if meta.get("gpu_peak_c") is not None else ""
    say(f"  {status:<8} {spec['slug']:<28} {test.id:<36} {meta.get('seconds', 0):>6}s{speed}{gpu}")
    return status


def check(output: Path, contestants: list[dict], tests: list, kind: str) -> bool:
    """Write the sub-stage's check.md: pass when every contestant of this kind has an answer file for every test."""
    if not tests:
        first = write_check(output, False, "no tests match the --category / --tests filters")
        say("  check: " + first)
        return False
    if not contestants:
        first = write_check(output, True, f"no {kind} contestants this round: nothing to do")
        say("  check: " + first)
        return True
    missing, thermal, failed = [], [], []
    for c in contestants:
        for t in tests:
            p = response_path(c["slug"], t, c["local"])
            if not p.exists():
                missing.append(f"{c['slug']} / {t.id}")
                continue
            st = read_frontmatter(p)[0].get("status")
            if st in RETRY_STATUSES:
                thermal.append(f"{c['slug']} / {t.id} (thermal-skipped: run again to retry)")
            elif st != "ok":
                failed.append(f"{c['slug']} / {t.id}: {st}")
    details = missing + thermal + failed
    if missing:
        first = write_check(output, False, f"{len(missing)} {kind} answers missing", details)
    else:
        first = write_check(output, True, f"{len(contestants) * len(tests)} {kind} answer files; "
                            f"{len(failed)} non-ok results (scored 0), {len(thermal)} thermal-skipped (left out of scores)",
                            details)
    say("  check: " + first)
    return first == "pass"
