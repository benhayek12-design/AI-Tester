# _shared - the factory: settings and reference every run uses

Stable across a round. Product (answers, scores, rankings) never lives here; it goes to `../stages/*/output/`.

| File | What it sets | Read by |
|---|---|---|
| [models.yaml](models.yaml) | the contestants and how to reach them | stage 01, stage 02 |
| [competition.yaml](competition.yaml) | answer limits, the judge model, review sampling, category weights | stages 02-05 |
| [safety.yaml](safety.yaml) | GPU heat limits for local models | stage 02 (`_tools/gpu_guard.py`) |
| [contestant-system-prompt.md](contestant-system-prompt.md) | the system prompt every contestant gets | stage 02 |
| [judge-prompt.md](judge-prompt.md) | how the judge scores | stage 03 |
| [rubrics/](rubrics/writing.md) | one rubric per judged category: [writing](rubrics/writing.md), [summarization](rubrics/summarization.md) | stage 03 |
| [rules.md](rules.md) | what keeps the contest fair | everyone |

Change these between rounds, not during one: archive first (`python _tools/archive_run.py "name"`).
