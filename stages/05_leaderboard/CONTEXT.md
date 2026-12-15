# 05_leaderboard - rank the contestants

One job: turn every final score into rankings: overall, per category, per test, and speed and reliability.

## Inputs
- Working (this run): `../03_score/output/`
- Working (this run): `../02_run/output/` (timings, tokens/s, GPU peaks)
- Reference (every run): `../../_shared/competition.yaml` (`category_weights`)

Do NOT load: test prompts, rubrics, the review queue.

## Process
1. Run `python _tools/run_all.py --stage leaderboard`.
2. Final score per answer = `human_score / 10` if a person gave one, else the machine score. Category score = mean of its tests. Overall = weighted mean of categories. Thermal-skipped tests are left out of averages, not scored 0.

## Outputs
- `leaderboard.md` -> `output/`: overall table, speed and reliability, human-review agreement.
- `results-by-test.md` -> `output/`: every test x every contestant.
- `leaderboard.csv` -> `output/`: the same, for spreadsheets.
- `report.html` -> `output/`: the visual report (charts and headline numbers, one self-contained file), built by `_tools/report.py`.
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every contestant has a final score for every test; `fail` lists the gaps (the leaderboard is still written, with incomplete rows marked `*`). A person reads the leaderboard before sharing it.
