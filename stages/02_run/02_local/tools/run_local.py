"""Stage 02.2: every ready local contestant answers every test: one model and one test at a time, under the GPU guard.

Run through `python _tools/run_all.py --stage run.local`. Runs after 02.1 because these are the long runs.
"""
from __future__ import annotations

from common import OUT_RUN_LOCAL, response_path
from gpu_guard import GpuGuard
from providers import make_provider
import answer
import office


def run(args, cfg) -> bool:
    log_dir = answer.set_log_dir(OUT_RUN_LOCAL)
    contestants, tests = answer.plan(args, local=True)
    todo = {c["slug"]: [t for t in tests if answer.needs_run(response_path(c["slug"], t, True), args)] for c in contestants}
    n = sum(len(v) for v in todo.values())
    answer.say(f"Local run: {len(tests)} tests x {len(contestants)} local contestants; to do now: {n} "
               "(already answered ones are skipped)")
    if args.dry_run:
        for slug, ts in todo.items():
            for t in ts:
                print(f"  would ask {slug} (local): {t.id}")
        return True
    office.start(OUT_RUN_LOCAL, contestants, tests, todo)
    if n:
        safety = cfg.get("safety", {})
        guard = GpuGuard(safety, log_dir / "gpu-temps.csv", enabled=not args.no_gpu_guard, say=answer.say)
        answer.say(guard.describe())
        if guard.enabled and not guard.active and not safety.get("allow_unmonitored", False):
            answer.say("  SKIPPING local models: no GPU temperature sensor was found, and running blind is off. "
                       "Install nvidia-smi / rocm-smi (see stages/02_run/02_local/CONTEXT.md), or set "
                       "allow_unmonitored: true in stages/02_run/02_local/references/safety.yaml, or pass --no-gpu-guard.")
            for c in contestants:
                office.done(c["slug"], "skipped", "no GPU temperature sensor, and running blind is off")
        else:
            system = answer.system_prompt()
            defaults = cfg.get("contestant_defaults", {})
            for c in contestants:
                tests_left = todo[c["slug"]]
                if not tests_left:
                    continue
                # Smallest context first, so a model is reloaded with a bigger window only a few times.
                tests_left.sort(key=lambda t: answer.context_need(c, t, system, cfg))
                answer.say(f"Local model {c['name']}: {len(tests_left)} tests")
                provider = make_provider(c, defaults)
                try:
                    for t in tests_left:
                        answer.run_one(c, provider, t, system, cfg, guard if guard.enabled else None, args)
                finally:
                    provider.unload()  # ejected when its tests are done, or if the run stops or crashes
                    answer.say(f"Local model {c['name']}: unloaded")
                    office.done(c["slug"])
                guard.reset_peak()
    return answer.check(OUT_RUN_LOCAL, contestants, tests, "local")
