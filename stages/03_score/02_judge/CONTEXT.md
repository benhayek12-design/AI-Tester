# 02_judge - the judge scores the open-ended parts

One job: for every answer 03.1 marked `needs_judge`, have the judge model score it against its rubric, blind to who wrote it, and combine that with the script parts into the final score.

## Inputs
- Working (this run): `../01_scripts/output/` (only files with `status: needs_judge`)
- Working (this run): `../../02_run/01_cloud/output/` and `../../02_run/02_local/output/` (the answer text)
- Reference (every run): `references/judge-prompt.md`
- Reference (every run): `references/rubrics/writing.md`
- Reference (every run): `references/rubrics/summarization.md`
- Reference (every run): `references/rubrics/workflow-design.md`
- Reference (every run): `../../../tests/` (each judged test's prompt and `## Judge notes`)
- Reference (every run): `../../../_shared/competition.yaml` (`judge:`)

Do NOT load: `_logs/`, answers that do not need the judge, which contestant wrote an answer (the judge is blind).

## Tools
- `tools/score_judge.py`: this sub-stage.
- `tools/judge.py`: calls the judge model with a fixed JSON reply shape.

## Process
1. If `../01_scripts/output/check.md` does not say pass, stop.
2. Run `python _tools/run_all.py --stage score.judge`. `--no-judge` skips the judge, leaving judged parts pending.
3. The judge is the model under `judge:` in competition.yaml, through an API key or your Claude subscription ([setup/subscriptions.md](../../../setup/subscriptions.md)). If the judge model is also a contestant, note it beside the results: it may favour its own style.
4. A judged score whose answer has not changed is kept, and so is a person's `human_score` on it.

## Outputs
- `<model>/<category>/<test>.md` -> `output/`: frontmatter `score` (0-1, script and judge parts combined), `parts`, `judge` (criteria, reasons, confidence), `needs_review`, `human_score`, `human_note`; a readable table below. Stage 04 reviews these files.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every judged answer has a final score, or no answer needs the judge; `fail` while any judged part is pending (no judge key, judge error).
