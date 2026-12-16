#!/usr/bin/env python3
"""Run the whole competition, or one stage of it. Run from the workspace root.

    python _tools/run_all.py                      every stage and sub-stage, stopping at a failed check
    python _tools/run_all.py --stage run          one stage: contestants|run|score|review|leaderboard
    python _tools/run_all.py --stage run.local    one sub-stage: run.cloud|run.local|score.scripts|score.judge
    python _tools/run_all.py --models local       only local models (or: cloud, or slugs: a,b)
    python _tools/run_all.py --category coding    only some categories (comma list)
    python _tools/run_all.py --tests coding/lru-cache
    python _tools/run_all.py --dry-run            show what stage 02 would ask, ask nothing

Safe to stop (Ctrl+C) and start again: finished answers and scores are kept.
"""
from __future__ import annotations

import argparse
import importlib
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import current_suite, load_config, load_dotenv  # noqa: E402  (also puts every stage's tools/ on the path)

# (key, title, module in that stage's tools/ folder). The order is the pipeline's order.
STAGES = [
    ("contestants", "01 contestants: who can answer", "contestants"),
    ("run.cloud", "02.1 run, cloud: every cloud contestant answers every test", "run_cloud"),
    ("run.local", "02.2 run, local: every local contestant answers, under the GPU guard", "run_local"),
    ("score.scripts", "03.1 score, scripts: every answer scored by script", "score_scripts"),
    ("score.judge", "03.2 score, judge: the judge scores the open-ended parts", "score_judge"),
    ("review", "04 review: queue a sample for a person", "review"),
    ("leaderboard", "05 leaderboard: rank the contestants", "leaderboard"),
]
KEYS = [s[0] for s in STAGES]


def expand(names: list[str]) -> list[str]:
    """`run` means both run sub-stages; `run.local` means just that one."""
    out = []
    for n in names:
        hits = [k for k in KEYS if k == n or k.startswith(n + ".")]
        if not hits:
            raise ValueError(n)
        out += [h for h in hits if h not in out]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", help="comma list of stages or sub-stages to run (default: all)")
    ap.add_argument("--models", help="comma list of contestant slugs/names, or 'local' / 'cloud'")
    ap.add_argument("--category", help="comma list of test categories")
    ap.add_argument("--tests", help="comma list of test ids (category/name) or names")
    ap.add_argument("--rerun", action="store_true", help="ask again even where an answer exists")
    ap.add_argument("--retry-errors", action="store_true", help="ask again where the last answer was an error/timeout")
    ap.add_argument("--rescore", action="store_true", help="score again even where a score exists (human scores kept)")
    ap.add_argument("--no-judge", action="store_true", help="skip the judge; judged parts stay pending")
    ap.add_argument("--no-ping", action="store_true", help="stage 01: list contestants without test-calling them")
    ap.add_argument("--no-gpu-guard", action="store_true", help="run local models with no heat checks (not advised)")
    ap.add_argument("--cloud-workers", type=int, help="cloud answers in parallel (default from competition.yaml)")
    ap.add_argument("--dry-run", action="store_true", help="show what stage 02 would ask, ask nothing")
    ap.add_argument("--keep-going", action="store_true", help="carry on to the next stage even if a check fails")
    ap.add_argument("--suite", choices=["1", "2"], help="test suite for this run (default: `suite:` in competition.yaml, else 1)")
    args = ap.parse_args(argv)
    if args.suite:
        os.environ["AITESTER_SUITE"] = args.suite

    load_dotenv()
    cfg = load_config()
    try:
        wanted = expand([s.strip() for s in args.stage.split(",")]) if args.stage else list(KEYS)
    except ValueError as e:
        ap.error(f"unknown stage '{e}'. Stages: contestants, run, score, review, leaderboard; "
                 f"sub-stages: {', '.join(k for k in KEYS if '.' in k)}")
    t0 = time.monotonic()
    print(f"Test suite {current_suite()}", flush=True)
    todo = [s for s in STAGES if s[0] in wanted]
    for i, (key, title, module_name) in enumerate(todo):
        print(f"\n=== {title} ===", flush=True)
        ok = importlib.import_module(module_name).run(args, cfg)
        later = [k for k, _, _ in todo[i + 1:]]
        if args.dry_run and key.startswith("run.") and not any(k.startswith("run.") for k in later):
            break  # a dry run asks nothing, so there is nothing to score
        if not ok and not args.keep_going and later:
            print(f"\nStopped: the {key} check did not pass (see its output/check.md). "
                  "Fix it and run again, or pass --keep-going.")
            return 1
    print(f"\nDone in {(time.monotonic() - t0) / 60:.1f} min.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped by you. Finished answers are saved; run the same command to continue.")
        sys.exit(130)
