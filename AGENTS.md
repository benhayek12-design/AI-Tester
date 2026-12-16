# AI-Tester - a competition between AI models

Every contestant model answers the same bank of tests; scripts and a judge model score the answers; a leaderboard ranks them.
Form: an ICM Pipeline, with a Shelf of tests and a Record library of finished rounds.

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the pipeline, in order; 02 and 03 split into sub-stages; each stage keeps its own `tools/`: [CONTEXT.md](CONTEXT.md) maps it |
| `tests/` | the question bank, one folder per test: [tests/CONTEXT.md](tests/CONTEXT.md), every test in [tests/_index.md](tests/_index.md) |
| `setup/` | first-time setup: install, keys, subscriptions, local models: [setup/CONTEXT.md](setup/CONTEXT.md) |
| `_shared/` | factory several stages read: contestants, competition settings, rules: [_shared/CONTEXT.md](_shared/CONTEXT.md) |
| `_templates/` | blank starters: a new test is a copy of [test.md](_templates/test.md) |
| `_tools/` | scripts more than one stage uses: [_tools/CONTEXT.md](_tools/CONTEXT.md) |
| `_archive/` | finished rounds, one record each: [_archive/CONTEXT.md](_archive/CONTEXT.md) |
| `_garbage/` | files set aside by hand, on this computer only (git-ignored); never load them, never route to them |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| a new machine or a first run | [setup](setup/CONTEXT.md) | stage 01 check |
| starting a competition | [01_contestants](stages/01_contestants/CONTEXT.md), or run `python _tools/run_all.py` for every stage | each output's `check.md` |
| a person wants buttons | `python _tools/control_panel.py` (or double-click `control-panel.bat` / `control-panel.command`) | the page in their browser |
| a check passed | the next numbered stage or sub-stage | its check |
| adding or editing a contestant | [_shared/models.yaml](_shared/models.yaml) | stage 01 check |
| adding a test | [tests/CONTEXT.md](tests/CONTEXT.md) | `python _tools/selftest.py` passes |
| asked for status | `stages/**/output/check.md`, then `stages/05_leaderboard/output/leaderboard.md` if it exists | report what exists |
| asked to review scores | [04_review](stages/04_review/CONTEXT.md) | the person's `human_score` entries |
| changing code | the stage's own `CONTEXT.md` (its Tools), then [_tools/CONTEXT.md](_tools/CONTEXT.md), "What else changes" | `python _tools/selftest.py` passes |
| starting a new round | `python _tools/archive_run.py "name"` | outputs empty again |

## The one rule

Nothing moves to the next stage or sub-stage until the last one's check passes. `run_all.py` enforces this.
Stage 04 is the one deliberate exception, explained in its contract.
