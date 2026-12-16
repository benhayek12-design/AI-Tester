# AI-Tester

A competition between AI models. Cloud and local models answer the same bank of tests (coding, debugging, maths and
logic, data extraction, long context, hallucination, puzzles, tool use, writing, summarization). Scripts and a judge
model score the answers, you spot-check a sample, and a leaderboard and a one-page visual report rank the models.
Local models run last, under a GPU heat guard.

## Quick start

```bash
pip install -r requirements.txt     # Python 3.10+. On Windows use `py` where this says `python`
python _tools/selftest.py           # no keys, no GPU: checks the whole pipeline with fake models
python _tools/control_panel.py      # the control panel in your browser (or double-click control-panel.bat)
```

Then add your models and keys with [setup/](setup/CONTEXT.md), including your
[Claude or ChatGPT subscription](setup/subscriptions.md) instead of an API key, or [local models](setup/local-models.md).

## The control panel

| Tab | What you do there |
|---|---|
| Home | **Run** with one button and watch the five steps; *More options* picks stages, models, categories and flags, and shows the matching command |
| Office | every model at its desk, live: loading, thinking, writing, resting or done. Click a desk for its notebook: its thinking and answer for each test, with the score |
| Models | switch models on and off; add LM Studio / Ollama models, Claude or ChatGPT through your subscription |
| Results | **Open report**; the leaderboard, per-test results, logs |
| Review | your spot-check: the judge's scores to check, with a count of how many are left; give your own 0-10 and **Update leaderboard** |
| Settings | the judge, API keys, the settings files, every script with its command line, and the GPU monitor |

Everything the panel does, the command line can do too: it runs the same scripts.

## Find your way around

The workspace follows ICM (Interpretable Context Methodology): numbered folders set the order, a folder that needs
instructions has a `CONTEXT.md`, and every result is a plain file you can open. The map is [AGENTS.md](AGENTS.md);
every test is listed in [tests/_index.md](tests/_index.md), and the fair-play rules are in [_shared/rules.md](_shared/rules.md).

**Suite 2** is harder: tougher versions of the categories plus real samples of MATH-500, MMLU-Pro, BIG-Bench Hard and
HumanEval ([tests-2/](tests-2/CONTEXT.md)). Pick the suite on the Home tab; fetch the benchmark samples once with
`python _tools/fetch_benchmarks.py`.
