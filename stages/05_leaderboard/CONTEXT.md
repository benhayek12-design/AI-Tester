# 05_leaderboard - rank the contestants

One job: turn every final score into rankings (overall, per category, per test, speed and reliability) and a one-page visual report.

## Inputs
- Working (this run): `../03_score/01_scripts/output/`
- Working (this run): `../03_score/02_judge/output/` (judged answers, with any `human_score`)
- Working (this run): `../02_run/01_cloud/output/` and `../02_run/02_local/output/` (timings, tokens/s, GPU peaks; the local run's gpu-temps.csv log for the report's temperature chart)
- Reference (every run): `../../_shared/competition.yaml` (`category_weights`)

Do NOT load: test prompts, rubrics, the review queue.

## Tools
- `tools/leaderboard.py`: this stage; computes every number once.
- `tools/report.py`: draws `report.html` from those numbers. `python stages/05_leaderboard/tools/report.py` rebuilds it alone.

## Process
1. Run `python _tools/run_all.py --stage leaderboard`.
2. Final score per answer = `human_score / 10` if a person gave one, else the machine score (the rule for which file holds it: [03_score](../03_score/CONTEXT.md)). Category score = mean of its tests. Overall = weighted mean of categories. Thermal-skipped tests are left out of averages, not scored 0.

## Outputs
- `leaderboard.md` -> `output/`: overall table, speed and reliability, human-review agreement.
- `results-by-test.md` -> `output/`: every test x every contestant.
- `leaderboard.csv` -> `output/`: the same, for spreadsheets.
- `report.html` -> `output/`: one self-contained page that works offline. Sections: headline (winner, counts, fastest, run time), overall ranking (cloud vs local), a colour grid of every model x category, speed, score vs speed, reliability (errors, refusals, heat skips, ran code), GPU temperature with its limits, the hardest tests, and judge vs you. Every chart has hover details and a Data table; it follows light/dark mode and prints cleanly.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every contestant has a final score for every test; `fail` lists the gaps (the leaderboard is still written, with incomplete rows marked `*`). A person reads the leaderboard before sharing it.
