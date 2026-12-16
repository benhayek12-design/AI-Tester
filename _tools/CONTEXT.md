# _tools - the scripts more than one stage uses

A script used by one stage lives in that stage's `tools/` folder and is named in its `CONTEXT.md`; only shared ones
live here. Run everything from the workspace root with Python 3.10+ (`pip install -r requirements.txt`).

| Script | Job |
|---|---|
| `run_all.py` | the entry point: every stage, or `--stage <stage or sub-stage>`; `--help` lists every option |
| `common.py` | paths, settings, contestant lists, frontmatter files, answer extraction; puts every stage's `tools/` on the import path |
| `providers.py` | talks to Claude (API or subscription), ChatGPT (subscription), OpenAI, Gemini, LM Studio, Ollama, any OpenAI-compatible server, and a mock |
| `context_window.py` | sizes a local model's context window for a test (used by providers, so by stages 01 and 02.2) |
| `control_panel.py` + `.html` | the local web page (127.0.0.1 only) that runs everything below with buttons |
| `selftest.py` | the whole pipeline with mock models and a fake overheating GPU, in a temp copy; also checks the test index and links |
| `test_index.py` | rebuilds each suite's `_index.md` (`tests/`, `tests-2/`) from the tests' frontmatter |
| `fetch_benchmarks.py` | fetches a fixed sample of MATH-500, MMLU-Pro, BIG-Bench Hard and HumanEval into `tests-2/bench-*` (git-ignored) |
| `archive_run.py` | moves every output into `_archive/<date>-<name>/` with a summary record, and rebuilds `_archive/_index.md` |
| `index.py`, `links.py` | from icm-architect (MIT): build an `_index.md` from records; check every link and contract input resolves |

## What else changes when you change something

| If you change | Also check |
|---|---|
| an answer file's frontmatter (`stages/02_run/tools/answer.py`) | `score_scripts.py`, `leaderboard.py`, `report.py`, the panel's Models tab |
| a score file's fields (`score_scripts.py`, `score_judge.py`) | `final_score_file()` in `common.py`, `review.py`, `leaderboard.py`, `report.py`, the panel's Review tab |
| a stage or sub-stage folder name | the paths at the top of `common.py`, `STAGES` in `run_all.py`, the routing table in `AGENTS.md` |
| a scorer method (`scorers.py`) | the methods table in `tests/CONTEXT.md` |
| a test's frontmatter | `python _tools/test_index.py` |
| the live file shape (`stages/02_run/tools/office.py`) | `office()` and `book()` in `control_panel.py`, the Office tab in `control_panel.html` |

Then run `python _tools/selftest.py`; it must pass.
