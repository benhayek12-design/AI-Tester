#!/usr/bin/env python3
"""Start a fresh competition round: move every stage's output into _archive/<date>-<label>/.

    python _tools/archive_run.py "round 1"

Nothing is deleted. The archived round keeps the same stages/ layout, so its links still work
relative to each other.
"""
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, STAGES, slugify  # noqa: E402


def main():
    label = slugify(sys.argv[1]) if len(sys.argv) > 1 else "round"
    dest = ROOT / "_archive" / f"{datetime.now():%Y-%m-%d-%H%M}-{label}"
    moved = 0
    for out in sorted(STAGES.glob("*/output")):
        for item in out.iterdir():
            if item.name == ".gitkeep":
                continue
            target = dest / out.relative_to(ROOT) / item.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(item), str(target))
            moved += 1
    print(f"Moved {moved} items to {dest.relative_to(ROOT)}" if moved else "Nothing to archive: all outputs are empty.")


if __name__ == "__main__":
    main()
