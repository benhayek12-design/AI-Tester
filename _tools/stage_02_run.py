"""Stage 02: every ready contestant answers every test. Cloud first, local last (they take longest).

One file per answer: stages/02_run/output/<model>/<category>/<test>.md. A finished answer is
never asked again, so a stopped run picks up where it left off.
"""
from __future__ import annotations

import copy
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from common import (FINAL_STATUSES, OUT_RUN, RETRY_STATUSES, SHARED, list_tests, read_frontmatter, response_path,
                    sha, write_check, write_frontmatter)
from gpu_guard import GpuGuard
from providers import ChatResult, GenerationTimeout, MockProvider, ProviderError, ThermalAbort, make_provider, SUBSCRIPTION_PROVIDERS
from stage_01_contestants import ready_contestants, select
import context_window
import toolsim

LOG_DIR = OUT_RUN / "_logs"
_print_lock = threading.Lock()


def say(msg: str) -> None:
    with _print_lock:
        print(msg, flush=True)
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_DIR / "run-log.md", "a", encoding="utf-8") as f:
            f.write(f"- {datetime.now():%Y-%m-%d %H:%M:%S} {msg.strip()}\n")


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
    facts = provider.ensure_context(context_need(spec, test, system, cfg), cfg) if local else {}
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
    transcript, calls = [], []
    total = ChatResult()
    for _turn in range(int(test.meta.get("max_turns", 8))):
        r = provider.chat(messages, system, max_tokens=max_tokens, timeout_s=timeout, abort_check=abort_check)
        total.seconds += r.seconds
        total.ttft_s = total.ttft_s if total.ttft_s is not None else r.ttft_s
        total.input_tokens = (total.input_tokens or 0) + (r.input_tokens or 0)
        total.output_tokens = (total.output_tokens or 0) + (r.output_tokens or 0)
        total.refused = total.refused or r.refused
        total.finish_reason = r.finish_reason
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
    total.extra.update(facts)
    return total, total.text, calls


def run_one(spec, provider, test, system, cfg, guard: GpuGuard | None, args) -> str:
    path = response_path(spec["slug"], test)
    local = spec["local"]
    meta = {"model": spec["name"], "model_slug": spec["slug"], "provider": spec["provider"], "model_id": spec["model"],
            "local": local, "test": test.id, "prompt_sha": sha(test.prompt),
            "started": datetime.now().isoformat(timespec="seconds")}
    thermal_retries = 0
    errors = 0
    text, calls, res = "", [], None
    while True:
        if guard and local:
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
    speed = f", {meta['tokens_per_s']} tok/s" if meta.get("tokens_per_s") else ""
    gpu = f", GPU peak {meta['gpu_peak_c']:.0f}°C" if meta.get("gpu_peak_c") is not None else ""
    say(f"  {status:<8} {spec['slug']:<28} {test.id:<36} {meta.get('seconds', 0):>6}s{speed}{gpu}")
    return status


def run(args, cfg) -> bool:
    contestants = select(ready_contestants(), args.models)
    tests = list_tests(args.category.split(",") if args.category else None, args.tests.split(",") if args.tests else None)
    if not contestants or not tests:
        print("  nothing to run (no ready contestants or no tests match the filters)")
        return False if args.dry_run else write_check(OUT_RUN, False, "nothing to run").startswith("pass")
    system = (SHARED / "contestant-system-prompt.md").read_text(encoding="utf-8").split("\n## Prompt\n", 1)[-1].strip()
    cloud = [c for c in contestants if not c["local"]]
    local = [c for c in contestants if c["local"]]
    jobs_cloud = [(c, t) for c in cloud for t in tests if needs_run(response_path(c["slug"], t), args)]
    jobs_local = {c["slug"]: [t for t in tests if needs_run(response_path(c["slug"], t), args)] for c in local}
    n_local = sum(len(v) for v in jobs_local.values())
    say(f"Run: {len(tests)} tests x {len(contestants)} contestants; to do now: {len(jobs_cloud)} cloud, {n_local} local "
        f"(already answered ones are skipped)")
    if args.dry_run:
        for c, t in jobs_cloud:
            print(f"  would ask {c['slug']}: {t.id}")
        for slug, ts in jobs_local.items():
            for t in ts:
                print(f"  would ask {slug} (local): {t.id}")
        return True

    defaults = cfg.get("contestant_defaults", {})
    # ---- cloud: several at once, they do not touch your GPU
    if jobs_cloud:
        providers = {c["slug"]: make_provider(c, defaults) for c in cloud}
        workers = int(args.cloud_workers or defaults.get("cloud_workers", 4))
        say(f"Cloud models: {len(jobs_cloud)} answers, {workers} at a time")
        # A subscription (claude_code, codex) has usage limits: by default 2 of its answers at once,
        # shared by all models on that subscription.
        limits: dict = {}

        def limit_key(c):
            return c["provider"] if c["provider"] in SUBSCRIPTION_PROVIDERS else c["slug"]

        for c in cloud:
            n = int(c.get("max_parallel", 2 if c["provider"] in SUBSCRIPTION_PROVIDERS else workers))
            limits.setdefault(limit_key(c), threading.Semaphore(n))

        def limited(c, t):
            with limits[limit_key(c)]:
                return run_one(c, providers[c["slug"]], t, system, cfg, None, args)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(limited, c, t) for c, t in jobs_cloud]
            for f in as_completed(futs):
                f.result()

    # ---- local: one model at a time, one test at a time, under the GPU guard
    if n_local:
        guard = GpuGuard(cfg.get("safety", {}), LOG_DIR / "gpu-temps.csv", enabled=not args.no_gpu_guard, say=say)
        say(guard.describe())
        if guard.enabled and not guard.active and not cfg.get("safety", {}).get("allow_unmonitored", False):
            say("  SKIPPING local models: no GPU temperature sensor was found, and running blind is off. "
                "Install nvidia-smi / rocm-smi (or see README, GPU heat safety), or set allow_unmonitored: true "
                "in _shared/safety.yaml, or pass --no-gpu-guard.")
        else:
            for c in local:
                todo = jobs_local[c["slug"]]
                if not todo:
                    continue
                # Smallest context first, so a model is reloaded with a bigger window only a few times.
                todo.sort(key=lambda t: context_need(c, t, system, cfg))
                say(f"Local model {c['name']}: {len(todo)} tests")
                provider = make_provider(c, defaults)
                for i, t in enumerate(todo):
                    run_one(c, provider, t, system, cfg, guard if guard.active else None, args)
                provider.unload()
                guard.reset_peak()

    # ---- check: every contestant has an answer file for every test
    missing, thermal, failed = [], [], []
    for c in contestants:
        for t in tests:
            p = response_path(c["slug"], t)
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
        first = write_check(OUT_RUN, False, f"{len(missing)} answers missing", details)
    else:
        first = write_check(OUT_RUN, True, f"{len(contestants) * len(tests)} answer files; "
                            f"{len(failed)} non-ok results (scored 0), {len(thermal)} thermal-skipped (left out of scores)",
                            details)
    say("  check: " + first)
    return first == "pass"
