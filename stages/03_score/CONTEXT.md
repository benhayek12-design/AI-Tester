# 03_score - score every answer

One job: give every answer from stage 02 a final 0-1 score, using the scorers its test lists. The stage is heavy, so it
runs as two sub-stages, split where cost and certainty change: scripts first (free, exact, no key), then the judge
model for the open-ended parts only (paid, needs a key or a subscription).

| Sub-stage | Job | Run alone |
|---|---|---|
| [01_scripts](01_scripts/CONTEXT.md) | every answer scored by script; judged tests marked `needs_judge` | `python _tools/run_all.py --stage score.scripts` |
| [02_judge](02_judge/CONTEXT.md) | the judge scores the open-ended part and combines the score | `python _tools/run_all.py --stage score.judge` |

`--stage score` runs both in order; `--rescore` scores again (a person's `human_score` is kept while the answer is unchanged).

## Which file holds an answer's final score
Every answer has a script score in `01_scripts/output/<model>/<category>/<test>.md`. If its `status` is
`needs_judge`, the final score is the judge's file at the same path under `02_judge/output/`; otherwise the script
score is final. `final_score_file()` in `_tools/common.py` applies this rule for every later stage.
