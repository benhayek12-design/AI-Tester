# _tools - the scripts more than one stage uses

Run everything from the workspace root. Python 3.10+, `pip install -r requirements.txt`.
A script used by one stage lives in that stage's `tools/` folder and is listed in its `CONTEXT.md`. Only shared ones live here.

| Script | Job |
|---|---|
| `run_all.py` | the entry point: every stage, or `--stage <stage or sub-stage>`; `--help` lists every option |
| `common.py` | paths, config, contestant lists, frontmatter files, answer extraction; puts every stage's `tools/` on the import path |
| `providers.py` | talks to Claude (Anthropic SDK, or your subscription via Claude Code), ChatGPT (your subscription via Codex CLI), OpenAI, Gemini, LM Studio, Ollama, any OpenAI-compatible server, and a mock |
| `context_window.py` | sizes a local model's context window for a test (used by providers, so by stages 01 and 02.2) |
| `control_panel.py` + `control_panel.html` | a local web page (127.0.0.1 only) with buttons for everything below |
| `selftest.py` | the whole pipeline with mock models and a fake overheating GPU, in a temp copy; also checks the test indexes and links |
| `test_index.py` | builds `tests/_index.md` and each category's `_index.md` from the tests' frontmatter |
| `archive_run.py` | moves every output into a round record in `_archive/` for a fresh round |
| `index.py` | builds an `_index.md` from records' frontmatter (used on `_archive/`; from icm-architect, MIT) |
| `links.py` | checks every link and contract input path resolves (from icm-architect, MIT) |

## The control panel

| Tab | What you do there |
|---|---|
| Home | **Run** with one button and watch progress through the five steps; *More options* picks stages, models, categories and flags, and shows the matching command |
| Models | switch models on and off; add LM Studio / Ollama models, Claude or ChatGPT through your subscription |
| Results | **Open report**; the leaderboard, per-test results, logs, and the spot-check sample to score yourself |
| Settings | the judge, API keys, the settings files, every script with its command line, and the GPU monitor |

The top bar shows the GPU temperature and whether something is running. Everything the panel does, the command line can do too: it runs the same scripts.

## What else changes when you change something

| If you change | Also check |
|---|---|
| an answer file's frontmatter (`stages/02_run/tools/answer.py`) | `score_scripts.py`, `leaderboard.py`, `report.py`, the panel's Models tab |
| a score file's fields (`score_scripts.py`, `score_judge.py`) | `final_score_file()` in `common.py`, `review.py`, `leaderboard.py`, `report.py`, the panel's Review tab |
| a stage or sub-stage folder name | the paths at the top of `common.py`, `STAGES` in `run_all.py`, the stage's links in `AGENTS.md` and `CONTEXT.md` |
| a scorer method (`scorers.py`) | the methods table in `tests/CONTEXT.md`, then `python _tools/selftest.py` |
| a test's frontmatter | `python _tools/test_index.py`, then `python _tools/selftest.py` |
