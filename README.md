# AI-Tester

A competition between AI models. Cloud and local models answer the same 34 tests in 10 categories. Scripts and a judge model score the answers, you spot-check a sample, and a leaderboard ranks the models. One command runs everything. Local models run last, under a GPU heat guard.

The workspace follows ICM (Interpretable Context Methodology, [icm-architect](https://github.com/RinDig/icm-architect)). Numbered stage folders set the order, each folder's `CONTEXT.md` says what it reads, does and writes, and every result is a plain file you can open. Agents start at [AGENTS.md](AGENTS.md); people can start here.

## What gets tested

| Category | Tests | How it is scored |
|---|---|---|
| Coding | 3 | hidden unit tests run against the code |
| Debugging | 3 | hidden unit tests run against the fixed code |
| Math & logic | 4 | exact answer |
| Data extraction | 3 | field-by-field JSON match |
| Long context | 3 | facts found in 8k / 32k / 100k-token documents |
| Hallucination | 5 | says "UNKNOWN" to trick questions, answers the real ones |
| Puzzles | 4 | maze walk, word ladder, sudoku and logic grid, checked by simulation |
| Tool use | 3 | well-formed tool calls, the right tools used, correct final answer |
| Writing | 3 | judge model + word count + required elements |
| Summarization | 3 | judge model + length and format rules |

Details and every scorer: [tests/CONTEXT.md](tests/CONTEXT.md). Rules that keep it fair: [_shared/rules.md](_shared/rules.md).

## Quick start

```bash
pip install -r requirements.txt          # Python 3.10+. On Windows use `py` where this says `python`
python _tools/selftest.py                # no keys, no GPU: checks the whole pipeline with fake models
```

1. **Keys.** Copy `.env.example` to `.env` and fill in the keys for the providers you use. For Claude (contestants or the judge) you can skip the key and run `ant auth login` once instead. If you do that inside Claude Code and it warns that its own `/login` is expiring, run `/login` first.
2. **Contestants.** Open [_shared/models.yaml](_shared/models.yaml), fill in model ids and set `enabled: true` on the ones you want. Examples are there for Claude, OpenAI, Gemini, OpenRouter, Ollama, LM Studio and llama.cpp.
3. **Run.**
   ```bash
   python _tools/run_all.py               # all 5 stages; safe to stop with Ctrl+C and run again
   ```
4. **Read** `stages/05_leaderboard/output/leaderboard.md`, then spot-check what you have time for in `stages/04_review/output/review-queue.md`.

Useful options: `--models local` or `--models cloud` (or slugs), `--category coding,writing`, `--tests puzzles/maze`, `--dry-run`, `--stage score`, `--retry-errors`, `--no-judge`. See `python _tools/run_all.py --help` for the rest.

## Local models

- **Ollama:** install it, `ollama pull <model>`, add an `ollama` entry in models.yaml. Set `options: {num_ctx: ...}`. Ollama's default context is small and silently cuts long prompts, so the long-context tests need it raised (models.yaml says by how much). Answer files record a warning when a prompt was cut.
- **LM Studio / llama.cpp / vLLM:** start the local server and use `provider: openai_compatible` with its `base_url`.
- Local models run **after** all cloud models, one model and one test at a time. Each model is unloaded from VRAM before the next one loads. These are the long runs. A useful pattern is cloud first (`--models cloud`), then local overnight (`--models local`).

## GPU heat safety

The guard watches the GPU before and during every local answer. It **never ends the run**: when the GPU is hot, it waits for it to cool and then carries on. The limits are in [_shared/safety.yaml](_shared/safety.yaml):

| GPU temperature | What happens |
|---|---|
| 80°C | warning printed |
| 85°C | the current answer finishes, then the run waits until the GPU is down to 70°C |
| 90°C | the answer is cut off immediately (the server stops generating), the run waits until 65°C, then that test starts again |

The guard also does the following:

- It adds a 10-second cool-down between local tests and a 5-minute break after every 45 minutes of work.
- It warns when VRAM is nearly full.
- It logs every reading to `stages/02_run/output/_logs/gpu-temps.csv`.
- It records each answer's peak temperature.

If one test is cut off 3 times, it is left out of scores (marked `thermal-skipped`, not scored 0) and tried again on the next run.

Sensors: `nvidia-smi` (NVIDIA, comes with the driver) and `rocm-smi` (AMD on Linux). On Apple Silicon the guard reads thermal pressure from `powermetrics`. That needs passwordless sudo for that one command (`sudo visudo -f /etc/sudoers.d/powermetrics`, add `<you> ALL=(root) NOPASSWD: /usr/bin/powermetrics`). If no sensor is found, local models are **skipped rather than run blind**. To override that, set `allow_unmonitored: true` or pass `--no-gpu-guard`. Run `python _tools/gpu_guard.py` to watch your GPU live.

## Where results go

Everything a run produces lands in the stage that made it. Every answer and every score is its own file, at the same path in both stages:

```
stages/01_contestants/output/contestants.md          who is ready, who was excluded and why
stages/02_run/output/<model>/<category>/<test>.md    each raw answer + timings, tokens/s, GPU peak
stages/02_run/output/_logs/                          run-log.md, gpu-temps.csv
stages/03_score/output/<model>/<category>/<test>.md  each score: script parts, judge reasons, your human_score
stages/04_review/output/review-queue.md              the sample for you to spot-check
stages/05_leaderboard/output/                        leaderboard.md, results-by-test.md, leaderboard.csv
stages/*/output/check.md                             each stage's verdict: pass, or fail: why
```

To start a fresh round, run `python _tools/archive_run.py "round 1"`. It moves every output into `_archive/` and deletes nothing.

## Judge and human review

The judge is a strong cloud model (`claude-opus-5-5`, set in [_shared/competition.yaml](_shared/competition.yaml)). It scores writing and summaries against [rubrics](_shared/rubrics/writing.md) and never sees which model wrote an answer. If the judge model is also a contestant, keep in mind it may favour its own style.

You do not have to check everything. Stage 04 queues about one random judged answer per model per judged category, plus every answer the judge itself was unsure about, up to 30. Open a score file, set `human_score:` (0-10), and your score replaces the judge's. The leaderboard shows how far you and the judge disagree.

## Adding tests

Copy [_templates/test.md](_templates/test.md) to `tests/<category>/<name>/test.md`, write the prompt, the scoring and a reference answer, then run `python _tools/selftest.py`. It fails unless your reference answer scores full marks.

## Good to know

- **Cost:** cloud contestants and the judge bill per token. The 100k-token test alone sends about 100k input tokens per cloud model. Try `--dry-run` and a single category first.
- **Model code runs on your machine** when coding answers are scored: in a temp folder, with a time limit, a memory cap on Linux/macOS, and no API keys in its environment. That is basic isolation, not a sandbox (see rules.md).
- **Claude contestants** are called through the official Anthropic SDK and never fall back to another model. The judge does fall back if Claude declines to score an answer.
