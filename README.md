# AI-Tester

A competition between AI models. Cloud and local models answer the same bank of tests ([the full list](tests/_index.md)): coding,
debugging, maths and logic, data extraction, long context, hallucination, puzzles, tool use, writing and
summarization. Scripts and a judge model score the answers, you spot-check a sample, and a leaderboard and a
one-page visual report rank the models. One command runs everything; local models run last, under a GPU heat guard.

## Quick start

```bash
pip install -r requirements.txt     # Python 3.10+. On Windows use `py` where this says `python`
python _tools/selftest.py           # no keys, no GPU: checks the whole pipeline with fake models
python _tools/control_panel.py      # the control panel in your browser (or double-click control-panel.bat)
```

Then add your models and keys: [setup/](setup/CONTEXT.md) walks you through it, including using your
[Claude or ChatGPT subscription](setup/subscriptions.md) instead of an API key, and [local models](setup/local-models.md)
with LM Studio or Ollama.

## How it is laid out

The workspace follows ICM (Interpretable Context Methodology, [icm-architect](https://github.com/RinDig/icm-architect)):
numbered folders set the order, each folder's `CONTEXT.md` says what it reads, does and writes, and every result is
a plain file you can open. People can start here; agents start at [AGENTS.md](AGENTS.md).

| Where | What |
|---|---|
| [The pipeline](CONTEXT.md) | five stages; *run* splits into cloud and local, *score* into scripts and the judge |
| [The tests](tests/_index.md) | every test, what it checks and how it is scored; [add your own](tests/CONTEXT.md) |
| [Results](stages/05_leaderboard/CONTEXT.md) | the leaderboard, per-test results, CSV and `report.html` |
| [Fair play](_shared/rules.md) | the rules that keep the contest fair, including that model code runs on your machine |
| [Past rounds](_archive/CONTEXT.md) | each finished round, with its winner |
