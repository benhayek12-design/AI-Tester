# 04_review - a person spot-checks a sample

One job: queue a small, fair sample of judge-scored answers for a person, who overrides any score they disagree with.

## Inputs
- Working (this run): `../03_score/02_judge/output/`
- Reference (every run): `../../_shared/competition.yaml` (`review:` sample size)

Do NOT load: script-only scores in `../03_score/01_scripts/` (nothing to second-guess), answers the queue does not list; you are not expected to check everything.

## Tools
- `tools/review.py`: this stage.

## Process
1. Run `python _tools/run_all.py --stage review`. It marks `review: queued` in the chosen judge score files: every answer the judge flagged as unsure, plus `per_model_category` random answers per contestant per judged category, up to `max_items`. Picks never change on re-runs.
2. Open `output/review-queue.md` (or the control panel's Review tab). For each row you have time for: read the answer, then set `human_score:` (0-10) and optionally `human_note:` in its score file.
3. Run `python _tools/run_all.py --stage review` again to refresh the done/to-do column, then rebuild the leaderboard.

## Outputs
- `review-queue.md` -> `output/` (generated; never edit it, edit the score files)

## Check
A person: reviews as many queued answers as time allows. This check never blocks the pipeline (a deliberate break from "every step blocks", because the person has limited time): unreviewed answers keep the judge's score, and the leaderboard shows how many were reviewed and how far the judge was from you.
