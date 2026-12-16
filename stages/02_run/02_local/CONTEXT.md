# 02_local - local contestants answer every test, under the GPU guard

One job: send each test to each ready local contestant, one model and one test at a time, without letting the GPU overheat.

## Inputs
- Working (this run): `../../01_contestants/output/contestants.md`
- Reference (every run): `../../../tests/`
- Reference (every run): `../references/contestant-system-prompt.md`
- Reference (every run): `references/safety.yaml`
- Reference (every run): `../../../_shared/models.yaml` (`context:`, `max_context:` per model)
- Reference (every run): `../../../_shared/competition.yaml` (`contestant_defaults:`, `auto_context:`)

Do NOT load: tests' `## Reference answer` or `## Judge notes`, `hidden_tests.py`, `../01_cloud/`, earlier rounds in `_archive/`.

## Tools
- `tools/run_local.py`: this sub-stage. It uses `../tools/answer.py` for each answer.
- `tools/gpu_guard.py`: the heat guard. `python stages/02_run/02_local/tools/gpu_guard.py` alone shows live temperatures.
- The context window is sized by `_tools/context_window.py`, shared because stage 01 loads local models too.

## Process
1. If `contestants.md` is missing, stop: run stage 01. Servers and models: [setup/local-models.md](../../../setup/local-models.md).
2. Run `python _tools/run_all.py --stage run.local`. Narrow with `--models`, `--category`, `--tests`; preview with `--dry-run`.
   To run the whole pipeline (answer, score, rank) for local models only: `python _tools/run_all.py --models local`.
3. Context window: before each test the window is sized to fit it (prompt + room for the answer, rounded up to a standard size, capped at the model's maximum and `max_context`). Tests run smallest-first, so LM Studio reloads a model only a few times. Each answer records `context_window`, plus `context_warning` if the test may not fit.
4. The GPU guard (limits in `references/safety.yaml`) never ends the run. It warns at `warn_c`. At `pause_c` the current answer finishes, then the run waits to cool to `resume_c`. At `critical_c` the answer is cut off, the run waits to cool to `critical_resume_c`, and that test starts again. After `max_thermal_retries` cut-offs one test is marked `thermal-skipped` (left out of scores) and retried next run. It also rests `cooldown_between_tests_seconds` between tests and `break_minutes` after every `max_continuous_minutes`, warns when VRAM is nearly full, and logs every reading. With no sensor (`allow_unmonitored: true`) it cannot see heat, so it rests longer on the clock instead: the `no_sensor_*` settings.
5. Memory: only one model is in memory at a time. Before loading, any other model LM Studio holds is unloaded, and a model that would not fit in free memory (file + context window + `ram_reserve_gb`, settings in `references/safety.yaml`) is refused and recorded as an error instead of freezing the machine. Each model is unloaded when its tests are done, even if the run stops.
6. Sensors: `nvidia-smi` (NVIDIA), `rocm-smi` (AMD on Linux), `powermetrics` thermal pressure on Apple Silicon (needs passwordless sudo for that one command: `sudo visudo -f /etc/sudoers.d/powermetrics`, add `<you> ALL=(root) NOPASSWD: /usr/bin/powermetrics`). With no sensor, local models are skipped rather than run blind; override with `allow_unmonitored: true` or `--no-gpu-guard`.

## Outputs
- `<model>/<category>/<test>.md` -> `output/` (shape: [02_run](../CONTEXT.md))
- `_logs/run-log.md` and `_logs/gpu-temps.csv` -> `output/`
- `_logs/live/` and `_logs/thinking/` -> `output/`: for the control panel's Office tab (shape: [02_run](../CONTEXT.md)); never scored
- `check.md` -> `output/`

## Check
The script writes `check.md`: `pass` when every ready local contestant has an answer file for every test, or when there are no local contestants this round. Thermal-skipped tests do not fail it (they are listed); a missing answer, such as local models skipped for want of a sensor, does.
