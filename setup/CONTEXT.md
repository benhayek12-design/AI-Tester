# setup - get this machine ready, once

Objective: install what AI-Tester needs and write down the decisions every round reads, so no run has to ask again.

## Inputs
- Reference (every run): `../.env.example`
- Reference (every run): `subscriptions.md` (only if you use a Claude or ChatGPT plan instead of API keys)
- Reference (every run): `local-models.md` (only if you run LM Studio or Ollama models)

Do NOT load: `stages/`, `tests/` (nothing here depends on them).

## Process
1. Install: `pip install -r requirements.txt` (Python 3.10+; on Windows use `py` where this says `python`).
2. Prove the pipeline works with no keys and no GPU: `python _tools/selftest.py`.
3. Decide the questions below, most easily in the control panel (`python _tools/control_panel.py`, or double-click
   `control-panel.bat` on Windows, `control-panel.command` on macOS). Each answer goes into one file.
4. Try a cheap round first: `python _tools/run_all.py --dry-run`, then one category (`--category math-logic`).

## Decisions, and where each one is written
1. **Which models compete?** One entry each in `_shared/models.yaml`, with `enabled: true`. The panel's Models tab
   adds local and subscription models for you.
2. **How is each one reached?** API keys go in `.env` (copy `.env.example`; never commit it). Plans:
   [subscriptions.md](subscriptions.md). Your own GPU: [local-models.md](local-models.md).
3. **Who judges writing and summaries?** `judge:` in `_shared/competition.yaml`: an API key or your Claude plan
   (one click in the panel's Settings tab).
4. **How much spot-checking will you do?** `review:` in `_shared/competition.yaml`.
5. **Do all categories count the same?** `category_weights:` in `_shared/competition.yaml`.
6. **Local models: does your GPU's sensor work?** `python stages/02_run/02_local/tools/gpu_guard.py`. Different heat
   limits go in `stages/02_run/02_local/references/safety.yaml`.
7. **What is your cloud budget?** Cloud contestants and the judge bill per token; `--dry-run` shows exactly what
   would be asked before anything is sent.

## Check
`python _tools/run_all.py --stage contestants` writes `pass` to `stages/01_contestants/output/check.md`: at least one
contestant answers. A person reads its excluded list and fixes the cause.
