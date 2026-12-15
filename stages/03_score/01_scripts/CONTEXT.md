# 01_scripts - score every answer by script

One job: run each test's script scorers (unit tests, exact answers, JSON, puzzles, tool use, text rules) on every answer, and mark which ones still need the judge.

## Inputs
- Working (this run): `../../02_run/01_cloud/output/`
- Working (this run): `../../02_run/02_local/output/`
- Reference (every run): `../../../tests/` (each test's `scoring:` list, its hidden tests for code, its answer key)
- Reference (every run): `../../../_shared/rules.md` (rule 8: model code runs on this machine)

Do NOT load: `_logs/`, the judge's references, `../02_judge/`, `stages/04_review/`.

## Tools
- `tools/score_scripts.py`: this sub-stage.
- `tools/scorers.py`: every script scorer; the methods and their fields are listed in [tests/CONTEXT.md](../../../tests/CONTEXT.md).

## Process
1. If neither run sub-stage has answers, stop: run stage 02.
2. Run `python _tools/run_all.py --stage score.scripts`.
3. Coding answers run in a temporary folder with a time limit, 1 GB of memory on Linux/macOS, and no API keys in the environment.
4. A score whose answer has not changed is kept; `--rescore` scores it again.

## Outputs
- `<model>/<category>/<test>.md` -> `output/`: frontmatter `status` (`scored`, `needs_judge` or `excluded`), `score` (0-1, final unless `needs_judge`), `parts` (each scorer's result), `judge_parts` (left for 03.2); a readable table below.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every answer has a script score, with a count of how many also need the judge; `fail` lists any answer a scorer crashed on.
