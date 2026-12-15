# AI-Tester - the pipeline

The flow in one line: check who can compete, ask every test (cloud, then local), score every answer (scripts, then the judge), spot-check a sample, rank.

| Stage | Job | Run alone |
|---|---|---|
| [01_contestants](stages/01_contestants/CONTEXT.md) | confirm each contestant answers | `--stage contestants` |
| [02_run](stages/02_run/CONTEXT.md) | every contestant answers every test | `--stage run` |
| ↳ [01_cloud](stages/02_run/01_cloud/CONTEXT.md) | cloud contestants, several at once | `--stage run.cloud` |
| ↳ [02_local](stages/02_run/02_local/CONTEXT.md) | local contestants, one at a time, GPU guarded | `--stage run.local` |
| [03_score](stages/03_score/CONTEXT.md) | every answer gets a final score | `--stage score` |
| ↳ [01_scripts](stages/03_score/01_scripts/CONTEXT.md) | script scorers, free and exact | `--stage score.scripts` |
| ↳ [02_judge](stages/03_score/02_judge/CONTEXT.md) | the judge scores open-ended parts | `--stage score.judge` |
| [04_review](stages/04_review/CONTEXT.md) | a person spot-checks a sample | `--stage review` |
| [05_leaderboard](stages/05_leaderboard/CONTEXT.md) | rank contestants, speed, reliability; the report | `--stage leaderboard` |

Every command is `python _tools/run_all.py` plus the flag shown; with no flag it runs everything in order and stops
at the first failed check. Stages 02 and 03 are routers: their sub-stages do the work, each with its own `tools/`,
`output/` and check. Each stage's or sub-stage's own `CONTEXT.md` holds its inputs, tools, outputs and check.

Factory (stable, every run): `_shared/` (what several stages read), each stage's `references/`, `tests/` (the question bank).
Product (new each round): each stage's or sub-stage's `output/`. Every answer and every score is its own file, at the
same `<model>/<category>/<test>.md` path in every output folder.

Status is whatever exists: a stage is complete when its `output/` holds its artifacts and `check.md` there says pass
(for 02 and 03, both sub-stages' checks). A `.gitkeep` that only keeps the empty folder in git does not count.
A finished round moves to `_archive/` with `python _tools/archive_run.py "name"`.
