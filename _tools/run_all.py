#!/usr/bin/env python3
"""Run the whole competition, or one stage of it. Run from the workspace root.

    python _tools/run_all.py                      all five stages, stopping at a failed check
    python _tools/run_all.py --stage run          just one stage (contestants|run|score|review|leaderboard)
    python _tools/run_all.py --models local       only local models (or: cloud, or slugs: a,b)
    python _tools/run_all.py --category coding    only some categories (comma list)
    python _tools/run_all.py --tests coding/lru-cache
    python _tools/run_all.py --dry-run            show what would be asked, ask nothing

Safe to stop (Ctrl+C) and start again: finished answers and scores are kept.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import load_config, load_dotenv  # noqa: E402
import stage_01_contestants, stage_02_run, stage_03_score, stage_04_review, stage_05_leaderboard  # noqa: E402,E401

STAGES = [
    ("contestants", "01 contestants: who can answer", stage_01_contestants),
    ("run", "02 run: every contestant answers every test", stage_02_run),
    ("score", "03 score: scripts and judge score each answer", stage_03_score),
    ("review", "04 review: queue a sample for a person", stage_04_review),
    ("leaderboard", "05 leaderboard: rank the contestants", stage_05_leaderboard),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", help="comma list of stages to run (default: all)")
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
    args = ap.parse_args(argv)

    load_dotenv()
    cfg = load_config()
    wanted = [s.strip() for s in args.stage.split(",")] if args.stage else [s[0] for s in STAGES]
    unknown = set(wanted) - {s[0] for s in STAGES}
    if unknown:
        ap.error(f"unknown stage(s): {', '.join(sorted(unknown))}")
    t0 = time.monotonic()
    for key, title, module in STAGES:
        if key not in wanted:
            continue
        print(f"\n=== {title} ===", flush=True)
        ok = module.run(args, cfg)
        if args.dry_run and key == "run":
            break
        if not ok and not args.keep_going and key != wanted[-1]:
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
