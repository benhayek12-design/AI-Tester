# 02_run - every contestant answers every test

One job: get one answer file per contestant per test. The stage is heavy, so it runs as two sub-stages,
split where you already pause: cloud models first (fast, parallel, billed), local models last (slow, one at a time, under the GPU guard).

| Sub-stage | Job |
|---|---|
| [01_cloud](01_cloud/CONTEXT.md) | cloud contestants answer, several at once |
| [02_local](02_local/CONTEXT.md) | local contestants answer, one at a time, GPU guarded |

`--stage run` runs both in order; 02.2 starts only if 02.1's check passes. A pattern that works: cloud during the day, local overnight.

## Shared by both sub-stages
- `references/contestant-system-prompt.md`: the system prompt every contestant gets (`_shared/rules.md`, rule 1).
- `tools/answer.py`: asks one contestant one test, retries API errors, writes the answer file, writes each sub-stage's check.
- `tools/toolsim.py`: the simulated tools and plain-text protocol for [tool-use tests](../../tests/CONTEXT.md).
- `tools/office.py`: what each model is doing right now, for the control panel's Office tab; never read by scoring.

## Every answer file
`<sub-stage>/output/<model>/<category>/<test>.md`: frontmatter (status, timings, tokens/s, tool calls; local also
context window and GPU peak) and the raw answer. Status `ok`, `error`, `timeout` and `refused` are final results
(non-ok scores 0); `thermal-skipped` is not a result and is retried on the next run. Answers already on disk are
skipped, so a stopped run continues where it left off: `--retry-errors` re-asks errors and timeouts, `--rerun` re-asks everything.

Beside each sub-stage's run log, `office.py` keeps `_logs/live/<model>.json` (status now: loading, thinking, writing,
resting, done; rewritten at most twice a second) and `_logs/thinking/<model>/<category>/<test>.txt` (the model's
thinking, where its provider shares it: LM Studio, Ollama, the Anthropic API; not the Claude or ChatGPT apps).
