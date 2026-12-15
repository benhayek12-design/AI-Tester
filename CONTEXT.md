# AI-Tester - the pipeline

The flow in one line: check who can compete, ask every test, score every answer, spot-check a sample, rank.

| Stage | Job | Run alone |
|---|---|---|
| [01_contestants](stages/01_contestants/CONTEXT.md) | confirm each contestant answers | `python _tools/run_all.py --stage contestants` |
| [02_run](stages/02_run/CONTEXT.md) | every contestant answers every test | `python _tools/run_all.py --stage run` |
| [03_score](stages/03_score/CONTEXT.md) | scripts and judge score answers | `python _tools/run_all.py --stage score` |
| [04_review](stages/04_review/CONTEXT.md) | a person spot-checks a sample | `python _tools/run_all.py --stage review` |
| [05_leaderboard](stages/05_leaderboard/CONTEXT.md) | rank contestants, speed, reliability | `python _tools/run_all.py --stage leaderboard` |

`python _tools/run_all.py` runs all five in order and stops at the first failed check. Each stage's own `CONTEXT.md` holds its inputs, outputs and check.

Factory (stable, every run): `_shared/` (settings, prompts, rubrics), `tests/` (the question bank).
Product (new each round): each stage's `output/`. Every answer and every score is its own file, at the same path in both stages:
`stages/02_run/output/<model>/<category>/<test>.md` and `stages/03_score/output/<model>/<category>/<test>.md`.

Status is whatever exists: a stage is complete when its `output/` holds its artifacts and `check.md` there says pass. A `.gitkeep` that only keeps the empty folder in git does not count. A finished round moves to `_archive/` with `python _tools/archive_run.py "name"`.
