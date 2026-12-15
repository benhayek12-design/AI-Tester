#!/usr/bin/env python3
"""Check the whole pipeline without any API key, GPU or network. Run after adding or editing tests.

    python _tools/selftest.py

It copies the workspace to a temporary folder (your real outputs are never touched) and runs all five
stages with two fake contestants:
  - "Mock Perfect" (cloud) answers every test with its `## Reference answer`. Every script-scored part
    must score 100: this proves each test's answer key, prompt and scorer agree.
  - "Mock Shrug" (local) always answers UNKNOWN, under a fake GPU that overheats, so the heat guard
    must cut an answer off, wait for it to cool, retry, and still finish the run.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
sys.path.insert(0, str(HERE))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="aitester-selftest-"))
    try:
        ignore = shutil.ignore_patterns(".git", "_archive", "__pycache__", ".env")
        shutil.copytree(SRC, tmp, ignore=ignore, dirs_exist_ok=True)
        for out in (tmp / "stages").glob("*/output"):
            shutil.rmtree(out)
            out.mkdir()
        (tmp / "_shared" / "models.yaml").write_text(
            "contestants:\n"
            "  - {name: Mock Perfect, provider: mock, model: reference, local: false}\n"
            "  - {name: Mock Shrug, provider: mock, model: dunno, behaviour: dunno, delay_s: 0.4, local: true}\n",
            encoding="utf-8")
        comp = (tmp / "_shared" / "competition.yaml").read_text(encoding="utf-8")
        comp = comp.replace("provider: anthropic", "provider: mock").replace("fallbacks: default", "fallbacks: null")
        (tmp / "_shared" / "competition.yaml").write_text(comp, encoding="utf-8")
        (tmp / "_shared" / "safety.yaml").write_text(
            "warn_c: 80\npause_c: 85\nresume_c: 70\ncritical_c: 90\ncritical_resume_c: 65\nmax_thermal_retries: 3\n"
            "poll_seconds: 0.05\ncooldown_between_tests_seconds: 0\nmax_continuous_minutes: 60\nbreak_minutes: 0\n",
            encoding="utf-8")
        env = dict(os.environ, AITESTER_ROOT=str(tmp), PYTHONIOENCODING="utf-8",
                   AITESTER_FAKE_GPU="60,60,60,93,93,88,80,70,64,60,60,60,60,87,80,72,69,60")
        print(f"selftest workspace: {tmp}")
        proc = subprocess.run([sys.executable, str(tmp / "_tools" / "run_all.py")], env=env, text=True,
                              capture_output=True, timeout=900)
        print(proc.stdout[-3000:])
        if proc.returncode != 0:
            print(proc.stderr[-3000:])
            print("SELFTEST FAILED: the pipeline did not finish")
            return 1
        os.environ["AITESTER_ROOT"] = str(tmp)
        import common
        problems = []
        for test in common.list_tests():
            meta, _ = common.read_frontmatter(common.score_path("mock-perfect", test))
            for part in meta.get("parts", []):
                if part["method"] != "judge" and part["score"] != 1.0:
                    problems.append(f"{test.id}: reference answer scored {part['score']} on {part['method']}: {part['detail']}")
            shrug, _ = common.read_frontmatter(common.score_path("mock-shrug", test))
            if shrug.get("status") not in ("scored", "excluded"):
                problems.append(f"{test.id}: Mock Shrug answer not scored ({shrug.get('status')})")
            if test.meta["scoring"][0]["method"] == "abstain":
                expect = 0.0 if test.meta["scoring"][0].get("answerable") else 1.0
                if shrug.get("score") not in (expect, None):
                    problems.append(f"{test.id}: UNKNOWN should score {expect}, got {shrug.get('score')}")
        log = (tmp / "stages" / "02_run" / "output" / "_logs" / "run-log.md").read_text(encoding="utf-8")
        if "cut off" not in log:
            problems.append("the GPU guard never cut a generation off (expected with the fake 93°C reading)")
        if not (tmp / "stages" / "02_run" / "output" / "_logs" / "gpu-temps.csv").exists():
            problems.append("no GPU temperature log written")
        board = tmp / "stages" / "05_leaderboard" / "output" / "leaderboard.md"
        if not board.exists() or "Mock Perfect" not in board.read_text(encoding="utf-8"):
            problems.append("no leaderboard")
        report = tmp / "stages" / "05_leaderboard" / "output" / "report.html"
        if not report.exists() or "Overall ranking" not in report.read_text(encoding="utf-8"):
            problems.append("no report.html")
        queue = tmp / "stages" / "04_review" / "output" / "review-queue.md"
        if not queue.exists():
            problems.append("no review queue")
        links = subprocess.run([sys.executable, "-I", str(tmp / "_tools" / "links.py"), str(tmp)],
                               capture_output=True, text=True)
        if links.returncode != 0:
            problems.append("broken links:\n" + links.stdout[-2000:])
        if problems:
            print("SELFTEST FAILED:")
            for p in problems:
                print("  - " + p)
            return 1
        print(f"SELFTEST PASSED: {len(common.list_tests())} tests, reference answers all score 100, "
              "GPU guard cut off, cooled and recovered, leaderboard, report and review queue built, all links resolve.")
        return 0
    finally:
        if "--keep" not in sys.argv:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
