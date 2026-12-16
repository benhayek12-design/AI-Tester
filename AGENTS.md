# AI-Tester - a competition between AI models

## Purpose
Every contestant model answers the same bank of tests; scripts and a judge model score the answers; a person
spot-checks a sample; a leaderboard and a visual report rank the models.

## Routing
| Task | Go to |
|---|---|
| First-time setup: install, keys, subscriptions, local models | [setup/](setup/CONTEXT.md) |
| Run a whole competition | `python _tools/run_all.py`, or the control panel: `python _tools/control_panel.py` |
| 01 Check which contestants answer | [stages/01_contestants/](stages/01_contestants/CONTEXT.md) |
| 02 Every contestant answers every test: cloud, then local | [stages/02_run/](stages/02_run/CONTEXT.md) |
| 03 Score every answer: scripts, then the judge | [stages/03_score/](stages/03_score/CONTEXT.md) |
| 04 A person spot-checks the judge's scores | [stages/04_review/](stages/04_review/CONTEXT.md) |
| 05 Rank the contestants, build the report | [stages/05_leaderboard/](stages/05_leaderboard/CONTEXT.md) |
| Add or edit a test | [tests/](tests/CONTEXT.md); every test is listed in [tests/_index.md](tests/_index.md) |
| Harder tests (suite 2) and real benchmark samples | [tests-2/](tests-2/CONTEXT.md); pick the suite per round with `suite:` in `_shared/competition.yaml` |
| Add or edit a contestant | `_shared/models.yaml` |
| Change answer limits, the judge, the review sample or category weights | `_shared/competition.yaml` |
| The fair-play rules | [_shared/rules.md](_shared/rules.md) |
| Change code | the stage's own `CONTEXT.md` (its Tools), then [_tools/](_tools/CONTEXT.md) |
| Report status | every `stages/**/output/check.md`, then `stages/05_leaderboard/output/leaderboard.md` |
| Start a new round | `python _tools/archive_run.py "name"`; finished rounds are listed in `_archive/_index.md` |

## Rules
- Read the relevant folder's `CONTEXT.md` before working, and load only what the task needs. Never load
  `_archive/` or `_garbage/` unless the task is about them.
- Stages run in number order, sub-stages too (02 splits into cloud then local, 03 into scripts then judge).
  One starts only when the previous `output/check.md` says `pass`; `run_all.py` enforces this. Stage 04 is the
  one exception: it never blocks, because a person reviews only what they have time for.
- Run every command from this folder.
- One fact, one home. `_shared/` holds only what several stages read; a file one stage reads lives in that
  stage's `references/`. Link to a fact; do not copy it.
- `output/` folders are generated: change the inputs or the code, never the outputs. A person's `human_score`
  in a judge score file is the one hand edit.
- Change tests, prompts and rubrics between rounds, not during one: archive the round first.
- After changing a test or code, run `python _tools/selftest.py`; it must pass.
