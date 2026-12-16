# 01_cloud - cloud contestants answer every test

One job: send each test's prompt to each ready cloud contestant, several at once, and save every answer as its own file.

## Inputs
- Working (this run): `../../01_contestants/output/contestants.md`
- Reference (every run): `../../../tests/`
- Reference (every run): `../references/contestant-system-prompt.md`
- Reference (every run): `../../../_shared/models.yaml`
- Reference (every run): `../../../_shared/competition.yaml` (`contestant_defaults:`)

Do NOT load: tests' `## Reference answer` or `## Judge notes` sections (never sent), `hidden_tests.py`, `../02_local/`, earlier rounds in `_archive/`.

## Tools
- `tools/run_cloud.py`: this sub-stage. It uses `../tools/answer.py` for each answer.

## Process
1. If `contestants.md` is missing, stop: run stage 01.
2. Run `python _tools/run_all.py --stage run.cloud`. Narrow with `--models`, `--category`, `--tests`; preview with `--dry-run`.
3. Answers run `cloud_workers` at a time (competition.yaml). A subscription contestant (Claude Code, Codex) runs at most `max_parallel` (default 2) at once, shared by every model on that plan: [setup/subscriptions.md](../../../setup/subscriptions.md).

## Outputs
- `<model>/<category>/<test>.md` -> `output/` (shape: [02_run](../CONTEXT.md))
- `_logs/run-log.md` -> `output/`
- `_logs/live/` and `_logs/thinking/` -> `output/`: for the control panel's Office tab (shape: [02_run](../CONTEXT.md)); never scored
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every ready cloud contestant has an answer file for every test (an error, timeout or refusal is a final result and scores 0), or when there are no cloud contestants this round. A missing answer fails the check and stops the pipeline before 02.2.
