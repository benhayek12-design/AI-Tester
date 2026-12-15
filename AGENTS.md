# AI-Tester - a competition between AI models

Every contestant model answers the same bank of tests; scripts and a judge model score the answers; a leaderboard ranks them.

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the pipeline, in execution order: [CONTEXT.md](CONTEXT.md) maps it |
| `tests/` | the question bank, one folder per test: [tests/CONTEXT.md](tests/CONTEXT.md) |
| `_shared/` | factory: contestants, judge, GPU limits, prompts, rubrics: [_shared/CONTEXT.md](_shared/CONTEXT.md) |
| `_templates/` | blank starters: a new test is a copy of [test.md](_templates/test.md) |
| `_tools/` | the scripts every stage runs: [_tools/CONTEXT.md](_tools/CONTEXT.md) |
| `_archive/` | finished rounds, moved here by `_tools/archive_run.py` (appears after the first archive) |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| starting a competition | [01_contestants](stages/01_contestants/CONTEXT.md), or run `python _tools/run_all.py` for all stages | each stage's `output/check.md` |
| a person wants buttons | `python _tools/control_panel.py` (or double-click `control-panel.bat` / `control-panel.command`) | the page in their browser |
| a stage's check passed | the next numbered stage | its check |
| adding or editing a contestant | [_shared/models.yaml](_shared/models.yaml) | stage 01 check |
| adding a test | [tests/CONTEXT.md](tests/CONTEXT.md) | `python _tools/selftest.py` passes |
| asked for status | `stages/*/output/check.md`, then `stages/05_leaderboard/output/leaderboard.md` if it exists | report what exists |
| asked to review scores | [04_review](stages/04_review/CONTEXT.md) | the person's `human_score` entries |
| starting a new round | `python _tools/archive_run.py "name"` | outputs empty again |

## The one rule

Nothing moves to the next stage until the last one's check passes. `run_all.py` enforces this.
