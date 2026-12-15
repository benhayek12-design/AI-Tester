# 01_contestants - confirm who can compete

One job: test-call every enabled contestant once and write the roster of those that answer.

## Inputs
- Reference (every run): `../../_shared/models.yaml`
- Reference (every run): `../../_shared/competition.yaml`
- Reference (every run): API keys from the .env file at the workspace root (copy .env.example); Claude also accepts `ant auth login` instead

Do NOT load: `tests/`, other stages' outputs.

## Tools
- `tools/contestants.py`: this stage. Contestant lists and `--models` filtering are shared, in `_tools/common.py`.

## Process
1. If no contestant has `enabled: true` in models.yaml, stop and say so. First-time setup: [setup/](../../setup/CONTEXT.md).
2. Run `python _tools/run_all.py --stage contestants` (add `--models local` or `--models cloud` to narrow it; `--no-ping` to list without calling).
3. Each contestant gets one tiny request ("Reply with OK"). Local models load into memory here, so the first call can take a minute.

## Outputs
- `contestants.md` -> `output/`: frontmatter `ready:` (the slugs stage 02 will run) and `excluded:` with reasons; a table for people.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when at least one contestant is ready. A person reads the `excluded` reasons (wrong model id, missing key, server not running) and fixes models.yaml or `.env` before stage 02.
