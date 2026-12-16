#!/usr/bin/env python3
"""Start a fresh competition round: move every stage's output into a round record in _archive/.

    python _tools/archive_run.py "round 1"

_archive/ is a record library: one folder per round, `_archive/<date>-<label>/`, holding that round's
outputs in the same stages/ layout (so its links still work relative to each other) and a CONTEXT.md
record with a status line, the winner and the counts. `_archive/_index.md` lists every round; it is
rebuilt here by `_tools/index.py`, never edited by hand. Nothing is deleted.
"""
import csv
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT_LEADERBOARD, ROOT, STAGES, current_suite, slugify  # noqa: E402

ARCHIVE = ROOT / "_archive"


def summary() -> tuple[str, int]:
    """The round's winner line and number of ranked contestants, read from the leaderboard before it moves."""
    board = OUT_LEADERBOARD / "leaderboard.csv"
    if not board.exists():
        return "no leaderboard was built", 0
    with open(board, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return "no contestants ranked", 0
    top = rows[0]
    return f"winner {top['contestant']} ({top['overall']}/100)", len(rows)


def main():
    label = slugify(sys.argv[1]) if len(sys.argv) > 1 else "round"
    when = datetime.now()
    dest = ARCHIVE / f"{when:%Y-%m-%d-%H%M}-{label}"
    winner, n_models = summary()
    moved = 0
    for out in sorted(STAGES.glob("**/output")):
        for item in out.iterdir():
            if item.name == ".gitkeep":
                continue
            target = dest / out.relative_to(ROOT) / item.name
            target.parent.mkdir(parents=True, exist_ok=True)
            item.replace(target)
            moved += 1
    if not moved:
        print("Nothing to archive: all outputs are empty.")
        return
    record = dest / "CONTEXT.md"
    record.write_text(
        "---\n"
        f"title: {json.dumps(sys.argv[1] if len(sys.argv) > 1 else 'round')}\n"
        f"description: {json.dumps(f'{when:%Y-%m-%d %H:%M}, suite {current_suite()}, {n_models} contestants, {winner}')}\n"
        "status: archived\n"
        "---\n"
        f"# {dest.name} - one archived round\n\n"
        f"{winner.capitalize()}. The leaderboard: "
        "[leaderboard.md](stages/05_leaderboard/output/leaderboard.md), the visual report: "
        "[report.html](stages/05_leaderboard/output/report.html).\n\n"
        "Read-only: this round is finished. Its files keep the stages/ layout they were made in.\n",
        encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(ROOT / "_tools" / "index.py"), str(ARCHIVE)], check=False)
    print(f"Moved {moved} items to {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
