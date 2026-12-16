"""Stage 02.1: every ready cloud contestant answers every test, several at once (they do not touch your GPU).

Run through `python _tools/run_all.py --stage run.cloud`.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import OUT_RUN_CLOUD, response_path
from providers import SUBSCRIPTION_PROVIDERS, make_provider
import answer
import office


def run(args, cfg) -> bool:
    answer.set_log_dir(OUT_RUN_CLOUD)
    contestants, tests = answer.plan(args, local=False)
    jobs = [(c, t) for c in contestants for t in tests if answer.needs_run(response_path(c["slug"], t, False), args)]
    answer.say(f"Cloud run: {len(tests)} tests x {len(contestants)} cloud contestants; to do now: {len(jobs)} "
               "(already answered ones are skipped)")
    if args.dry_run:
        for c, t in jobs:
            print(f"  would ask {c['slug']}: {t.id}")
        return True
    office.start(OUT_RUN_CLOUD, contestants, tests, {c["slug"]: [t for k, t in jobs if k is c] for c in contestants})
    if jobs:
        defaults = cfg.get("contestant_defaults", {})
        system = answer.system_prompt()
        providers = {c["slug"]: make_provider(c, defaults) for c in contestants}
        workers = int(args.cloud_workers or defaults.get("cloud_workers", 4))
        answer.say(f"Cloud models: {len(jobs)} answers, {workers} at a time")
        # A subscription (claude_code, codex) has usage limits: by default 2 of its answers at once,
        # shared by all models on that subscription.
        limits: dict = {}

        def limit_key(c):
            return c["provider"] if c["provider"] in SUBSCRIPTION_PROVIDERS else c["slug"]

        for c in contestants:
            n = int(c.get("max_parallel", 2 if c["provider"] in SUBSCRIPTION_PROVIDERS else workers))
            limits.setdefault(limit_key(c), threading.Semaphore(n))

        def limited(c, t):
            with limits[limit_key(c)]:
                return answer.run_one(c, providers[c["slug"]], t, system, cfg, None, args)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            for f in as_completed([pool.submit(limited, c, t) for c, t in jobs]):
                f.result()
    for c in contestants:
        office.done(c["slug"])
    return answer.check(OUT_RUN_CLOUD, contestants, tests, "cloud")
