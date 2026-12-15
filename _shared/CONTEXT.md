# _shared - the factory every stage reads

Stable across a round. Only what more than one stage reads lives here; a reference only one stage reads lives in
that stage's own `references/` folder (the contestant system prompt in stage 02, GPU limits in 02.2, the judge
prompt and rubrics in 03.2). Product (answers, scores, rankings) never lives here; it goes to each stage's `output/`.

| File | What it sets | Read by |
|---|---|---|
| [models.yaml](models.yaml) | the contestants and how to reach them | stages 01-03, the control panel |
| [competition.yaml](competition.yaml) | answer limits, context window sizing, the judge, review sampling, category weights | stages 01-05 |
| [rules.md](rules.md) | what keeps the contest fair | everyone |

First-time answers for these files: [setup/questionnaire.md](../setup/questionnaire.md).
Change them between rounds, not during one: archive first (`python _tools/archive_run.py "name"`).
