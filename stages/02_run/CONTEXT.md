# 02_run - every contestant answers every test

One job: send each test's prompt to each ready contestant and save every answer as its own file. Cloud models first (several at once), local models last (one at a time, under the GPU heat guard).

## Inputs
- Working (this run): `../01_contestants/output/contestants.md`
- Reference (every run): `../../tests/`
- Reference (every run): `../../_shared/models.yaml`
- Reference (every run): `../../_shared/competition.yaml`
- Reference (every run): `../../_shared/safety.yaml`
- Reference (every run): `../../_shared/contestant-system-prompt.md`

Do NOT load: tests' `## Reference answer` or `## Judge notes` sections (never sent), `hidden_tests.py`, earlier rounds in `_archive/`.

## Process
1. If `contestants.md` is missing, stop: run stage 01.
2. Run `python _tools/run_all.py --stage run`. Narrow with `--models`, `--category`, `--tests`; preview with `--dry-run`.
3. Answers already on disk are skipped, so a stopped run continues where it left off. `--retry-errors` re-asks errors and timeouts; `--rerun` re-asks everything.
4. Local models, context window: before each test the window is sized to fit it (`_tools/context_window.py`; `auto_context:` in competition.yaml, `context:` / `max_context:` per model). Ollama gets it per request; LM Studio reloads the model only when a bigger window is needed, and tests run smallest-first so that happens rarely. Each answer file records `context_window`, and `context_warning` if the test may not fit.
5. Local models, the GPU guard (limits in safety.yaml): at `pause_c` the current answer finishes, then the run waits to cool to `resume_c`; at `critical_c` the answer is cut off, the run waits to cool to `critical_resume_c`, and that test starts again. The run never ends because of heat. After `max_thermal_retries` cut-offs on one test, that test is marked `thermal-skipped` (left out of scores) and retried on the next run. With no temperature sensor found, local models are skipped rather than run blind.

## Outputs
- `<model>/<category>/<test>.md` -> `output/`: frontmatter (status, timings, tokens/s, GPU peak, tool calls) and the raw answer.
- `_logs/run-log.md` and `_logs/gpu-temps.csv` -> `output/`
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every ready contestant has an answer file for every test (an error, timeout or refusal is a final result and scores 0). A missing answer fails the check and stops the pipeline.
