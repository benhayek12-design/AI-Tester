#!/usr/bin/env python3
"""Check the whole pipeline without any API key, GPU or network. Run after adding or editing tests.

    python _tools/selftest.py

It copies the workspace to a temporary folder (your real outputs are never touched) and runs every
stage and sub-stage with two fake contestants:
  - "Mock Perfect" (cloud) answers every test with its `## Reference answer`. Every script-scored part
    must score 100: this proves each test's answer key, prompt and scorer agree.
  - "Mock Shrug" (local) always answers UNKNOWN, under a fake GPU that overheats, so the heat guard
    must cut an answer off, wait for it to cool, retry, and still finish the run.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
sys.path.insert(0, str(HERE))


def check_round(tmp: Path, common, tests: list) -> list[str]:
    """Everything one finished round must show: perfect reference answers, scored shrugs, the GPU guard, outputs."""
    problems = []
    for test in tests:
        meta, _ = common.final_score_file("mock-perfect", test.id)
        if meta.get("status") != "scored":
            problems.append(f"{test.id}: Mock Perfect has no final score ({meta.get('status', 'no score file')})")
        for part in meta.get("parts", []):
            if part["method"] != "judge" and part["score"] != 1.0:
                problems.append(f"{test.id}: reference answer scored {part['score']} on {part['method']}: {part['detail']}")
        shrug, _ = common.final_score_file("mock-shrug", test.id)
        if shrug.get("status") not in ("scored", "excluded"):
            problems.append(f"{test.id}: Mock Shrug answer not scored ({shrug.get('status')})")
        if test.meta["scoring"][0]["method"] == "abstain":
            expect = 0.0 if test.meta["scoring"][0].get("answerable") else 1.0
            if shrug.get("score") not in (expect, None):
                problems.append(f"{test.id}: UNKNOWN should score {expect}, got {shrug.get('score')}")
    local_out = tmp / "stages" / "02_run" / "02_local" / "output"
    log = (local_out / "_logs" / "run-log.md").read_text(encoding="utf-8")
    if "cut off" not in log:
        problems.append("the GPU guard never cut a generation off (expected with the fake 93°C reading)")
    if not (local_out / "_logs" / "gpu-temps.csv").exists():
        problems.append("no GPU temperature log written")
    board = tmp / "stages" / "05_leaderboard" / "output" / "leaderboard.md"
    if not board.exists() or "Mock Perfect" not in board.read_text(encoding="utf-8"):
        problems.append("no leaderboard")
    report = tmp / "stages" / "05_leaderboard" / "output" / "report.html"
    if not report.exists() or "Overall ranking" not in report.read_text(encoding="utf-8"):
        problems.append("no report.html")
    if not (tmp / "stages" / "04_review" / "output" / "review-queue.md").exists():
        problems.append("no review queue")
    return problems


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="aitester-selftest-"))
    try:
        base = shutil.ignore_patterns(".git", "__pycache__", ".env", "_garbage")

        def ignore(folder, names):  # past rounds stay behind; the _archive shelf's own files come along
            skip = set(base(folder, names))
            if Path(folder).name == "_archive":
                skip |= {n for n in names if (Path(folder) / n).is_dir()}
            return skip
        shutil.copytree(SRC, tmp, ignore=ignore, dirs_exist_ok=True)
        (tmp / "_shared" / "models.yaml").write_text(
            "contestants:\n"
            "  - {name: Mock Perfect, provider: mock, model: reference, local: false}\n"
            "  - {name: Mock Shrug, provider: mock, model: dunno, behaviour: dunno, delay_s: 0.4, local: true}\n",
            encoding="utf-8")
        comp = (tmp / "_shared" / "competition.yaml").read_text(encoding="utf-8")
        # Whatever judge is configured (API, subscription...), the selftest uses the mock one.
        comp = re.sub(r"(?m)^(judge:\n(?:[ \t#].*\n|\n)*?[ \t]+provider:)[ \t]*\S+", r"\1 mock", comp, count=1)
        comp = comp.replace("fallbacks: default", "fallbacks: null")
        (tmp / "_shared" / "competition.yaml").write_text(comp, encoding="utf-8")
        (tmp / "stages" / "02_run" / "02_local" / "references" / "safety.yaml").write_text(
            "warn_c: 80\npause_c: 85\nresume_c: 70\ncritical_c: 90\ncritical_resume_c: 65\nmax_thermal_retries: 3\n"
            "poll_seconds: 0.05\ncooldown_between_tests_seconds: 0\nmax_continuous_minutes: 60\nbreak_minutes: 0\n",
            encoding="utf-8")
        print(f"selftest workspace: {tmp}")
        os.environ["AITESTER_ROOT"] = str(tmp)
        import common
        problems, counts = [], {}
        for suite in common.SUITES:
            if not common.SUITES[suite].is_dir():
                continue
            for out in (tmp / "stages").glob("**/output"):  # each suite starts from empty outputs, as a new round would
                shutil.rmtree(out)
                out.mkdir()
            env = dict(os.environ, AITESTER_ROOT=str(tmp), AITESTER_SUITE=suite, PYTHONIOENCODING="utf-8",
                       AITESTER_FAKE_GPU="60,60,60,93,93,88,80,70,64,60,60,60,60,87,80,72,69,60")
            proc = subprocess.run([sys.executable, str(tmp / "_tools" / "run_all.py")], env=env, text=True,
                                  capture_output=True, timeout=1800)
            print(f"--- suite {suite}\n" + proc.stdout[-1500:])
            if proc.returncode != 0:
                print(proc.stderr[-3000:])
                print(f"SELFTEST FAILED: the suite {suite} pipeline did not finish")
                return 1
            tests = common.list_tests(suite=suite)
            counts[suite] = len(tests)
            problems += [f"suite {suite}: {x}" for x in check_round(tmp, common, tests)]
        index = subprocess.run([sys.executable, "-I", str(HERE / "test_index.py"), "--check"],
                               capture_output=True, text=True, env=dict(os.environ, AITESTER_ROOT=str(SRC)))
        if index.returncode != 0:
            problems.append("test indexes out of date:\n" + index.stdout[-1000:])
        links = subprocess.run([sys.executable, "-I", str(tmp / "_tools" / "links.py"), str(tmp)],
                               capture_output=True, text=True)
        if links.returncode != 0:
            problems.append("broken links:\n" + links.stdout[-2000:])
        if problems:
            print("SELFTEST FAILED:")
            for p in problems:
                print("  - " + p)
            return 1
        print("SELFTEST PASSED: " + ", ".join(f"suite {k}: {v} tests" for k, v in counts.items())
              + "; reference answers all score 100, GPU guard cut off, cooled and recovered, leaderboard, report and "
              "review queue built, all links resolve.")
        return 0
    finally:
        if "--keep" not in sys.argv:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
