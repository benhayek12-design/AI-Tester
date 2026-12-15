# setup - configure the factory once, before the first round

One job: get this machine ready and fill in the settings every round reads, so no run has to ask again.

## Inputs
- Reference (every run): `questionnaire.md` (what to decide, and which file each answer goes into)
- Reference (every run): `../.env.example`
- Reference (every run): `subscriptions.md` (only if you use a Claude or ChatGPT plan instead of API keys)
- Reference (every run): `local-models.md` (only if you run LM Studio or Ollama models)

Do NOT load: `stages/`, `tests/` (nothing here depends on them).

## Process
1. Install: `pip install -r requirements.txt` (Python 3.10+; on Windows use `py` where this says `python`).
2. Prove the pipeline works with no keys and no GPU: `python _tools/selftest.py`.
3. Answer [the questionnaire](questionnaire.md), most easily in the control panel: `python _tools/control_panel.py`, or double-click `control-panel.bat` (Windows) or `control-panel.command` (macOS). What each tab does: [_tools/CONTEXT.md](../_tools/CONTEXT.md).
4. Try a cheap round first: `python _tools/run_all.py --dry-run`, then one category (`--category math-logic`). Cloud contestants and the judge bill per token; the 100k-token test alone sends about 100k input tokens per cloud model.

## Outputs
- `../_shared/models.yaml`: the contestants
- `../_shared/competition.yaml`: the judge, review sample, category weights
- `../stages/02_run/02_local/references/safety.yaml`: GPU heat limits, if the defaults do not suit your card
- `.env` at the workspace root: API keys, if any (git-ignored; never commit it)

## Check
`python _tools/run_all.py --stage contestants` writes a `pass` to `stages/01_contestants/output/check.md`: at least one contestant answers. A person reads its excluded list and fixes the cause.
