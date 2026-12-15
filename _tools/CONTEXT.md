# _tools - the scripts the stages run

Run everything from the workspace root. Python 3.10+, `pip install -r requirements.txt`.

| Script | Job |
|---|---|
| `control_panel.py` + `control_panel.html` | a local web page (127.0.0.1 only) with buttons for everything below |
| `run_all.py` | the entry point: all stages, or `--stage <name>`; `--help` lists every option |
| `stage_01_contestants.py` ... `stage_05_leaderboard.py` | one module per stage, called by run_all |
| `providers.py` | talks to Claude (Anthropic SDK, or your subscription via Claude Code), ChatGPT (your subscription via Codex CLI), OpenAI, Gemini, LM Studio, Ollama, any OpenAI-compatible server, and a mock |
| `context_window.py` | sizes each local model's context window for each test |
| `gpu_guard.py` | GPU heat safety; `python _tools/gpu_guard.py` alone shows live temperatures |
| `scorers.py` | every script scorer (unit tests, exact answers, JSON, puzzles, tool use, text rules) |
| `judge.py` | the judge model, with a fixed JSON reply shape |
| `toolsim.py` | the simulated tools and the plain-text tool protocol for tool-use tests |
| `generators.py` | builds long-context prompts from a seed |
| `common.py` | paths, config, frontmatter files, answer extraction |
| `selftest.py` | the whole pipeline with mock models and a fake overheating GPU, in a temp copy |
| `report.py` | builds `stages/05_leaderboard/output/report.html`: charts, headline numbers, no long text |
| `archive_run.py` | moves every stage's output to `_archive/<date>-<name>/` for a fresh round |
| `links.py` | checks every link and contract input path resolves (from icm-architect, MIT) |
