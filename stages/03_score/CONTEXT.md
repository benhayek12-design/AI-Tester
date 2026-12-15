# 03_score - score every answer

One job: score each answer from stage 02 with the scorers its test lists: scripts for anything with a right answer, the judge model for open-ended writing.

## Inputs
- Working (this run): `../02_run/output/`
- Reference (every run): `../../tests/` (each test's scoring list, hidden tests and judge notes)
- Reference (every run): `../../_shared/judge-prompt.md`
- Reference (every run): `../../_shared/rubrics/writing.md`
- Reference (every run): `../../_shared/rubrics/summarization.md`
- Reference (every run): `../../_shared/competition.yaml` (`judge:`)

Do NOT load: `_logs/`, `stages/04_review/`, which contestant wrote an answer (the judge is blind).

## Process
1. If `../02_run/output/check.md` does not say pass, stop.
2. Run `python _tools/run_all.py --stage score`. `--no-judge` scores the script parts only (judged parts stay pending); `--rescore` scores again.
3. Coding answers run on this machine in a temporary folder with a time limit (see `_shared/rules.md`, rule 8).
4. A score whose answer has not changed is kept; a person's `human_score` is kept as long as the answer it judged is unchanged.

## Outputs
- `<model>/<category>/<test>.md` -> `output/`: frontmatter `score` (0-1), `parts` (each scorer's result), `judge` (criteria, reasons, confidence), `human_score`, `human_note`; a readable table below.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every answer has a final score, `fail` while any judged part is pending (no judge key, judge error).
