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
python _tools/control_panel.py           # opens the control panel in your browser
```

On Windows you can double-click `control-panel.bat` instead; on macOS, `control-panel.command`.

### The control panel

A simple page on your own computer (it only listens on `127.0.0.1`) with four tabs:

| Tab | What you do there |
|---|---|
| Home | **Run** with one button and watch progress through the five steps; *More options* picks stages, models, categories and flags, and shows the matching command |
| Models | switch models on and off; add your LM Studio / Ollama models, Claude through your subscription, or ChatGPT through your subscription |
| Results | **Open report** for the visual report; the leaderboard (speed and other details fold out), per-test results, logs, and the spot-check sample to score yourself |
| Settings | the judge, API keys, the settings files, every script with its command line, and the GPU monitor |

The top bar shows the GPU temperature and whether something is running; click the run status to see the live log. Everything the panel does, the command line can do too: it runs the same scripts.

### Your first run

1. **Models.** In the panel's Models tab, add your local models, and Claude through your subscription if you like (see below). Or edit [_shared/models.yaml](_shared/models.yaml) by hand.
2. **Keys** (only for API models). Paste them in Settings, or copy `.env.example` to `.env`. Claude through your subscription and local models need no key.
3. **Run everything**, then read the Results tab and spot-check what you have time for in Review.

## Using your Claude or ChatGPT subscription (no API key)

A Claude or ChatGPT plan does not include API access: the APIs are separate, pay-per-token accounts. To use your plans instead, AI-Tester drives each company's own command-line app, signed in with your subscription:

| Plan | App to install, then sign in once | Provider in models.yaml |
|---|---|---|
| Claude Pro / Max | Claude Code ([docs](https://code.claude.com/docs)); run `claude` and sign in | `claude_code` |
| ChatGPT Plus / Pro | Codex CLI (`npm install -g @openai/codex`); run `codex login` and choose *Sign in with ChatGPT* | `codex` |

Then in the panel go to Models, *Add a model*, and press **Add** on the Claude or ChatGPT tile. For the judge, choose *Claude via your subscription* in Settings.

How it behaves:

- **Each answer is one run of the app**, with the competition's own instructions in place of the app's, in an empty temporary folder.
- **API keys are hidden** from those runs, so they always bill your plan, never the API.
- **Plan limits apply.** At most 2 answers per plan run at once (`max_parallel` to change it). A full round is about 34 answers per model, plus about 6 judge calls per contestant when the judge is on your plan. If you hit a limit, the remaining answers are recorded as errors; run again later with *Retry errors*.
- **Claude Code** has its tools switched off completely.
- **Codex** cannot switch its shell off. It runs read-only, with web search off and an instruction not to use tools. If a model runs a command anyway, its answer file records `commands_run` and the leaderboard's *Ran code* column counts it, so you can judge whether that is fair.
- **No first-token time** is reported by either app, so that column stays empty for these models.

If you would rather pay per token: `provider: anthropic` with an API key (or `ant auth login` once; if you do that inside Claude Code and it warns that its own `/login` is expiring, run `/login` first), or `provider: openai` with `OPENAI_API_KEY`.

## Local models: LM Studio or Ollama

**LM Studio is enough; you do not need Ollama.** Both work, and both get an automatic context window.

- **LM Studio (0.4 or newer):** start the server in LM Studio's Developer tab (port 1234). In the panel, Models → *Add local models* lists everything you have downloaded. AI-Tester loads each model itself through LM Studio's REST API, with the context window each test needs, and unloads it when that model is done.
- **Ollama:** install it, `ollama pull <model>`, and the panel lists it the same way.
- Local models run **after** all cloud models, one model and one test at a time. These are the long runs. A useful pattern is cloud first (`--models cloud`), then local overnight (`--models local`).

### Automatic context window

Local servers read only as many tokens as their context window holds and silently cut off the rest. A too-small window would fail the long-context tests for the wrong reason, and a huge one wastes VRAM on every short test. So before each test, AI-Tester estimates the prompt plus room for the answer and rounds it up to a standard size (4k, 8k, 16k, 32k, 48k, 64k, 96k, 128k...). The size is capped at the model's own maximum and at your `max_context`, if set.

- **Ollama** gets the size with each request.
- **LM Studio** reloads the model only when a test needs a bigger window. Tests run smallest-first, so that happens only a few times per model.

Each answer file records the `context_window` it used. If a test may not fit in the model's maximum, the file also gets a `context_warning`. Tune it in `auto_context:` in competition.yaml. Per model, set `context: 32768` to fix the size, or `max_context: 65536` to cap it for your VRAM. llama.cpp's server cannot be resized from outside: start it with a large `-c`.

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
stages/05_leaderboard/output/                        report.html, leaderboard.md, results-by-test.md, leaderboard.csv
stages/*/output/check.md                             each stage's verdict: pass, or fail: why
```

To start a fresh round, run `python _tools/archive_run.py "round 1"`. It moves every output into `_archive/` and deletes nothing.

## The report

One page of charts and headline numbers, rebuilt after every leaderboard. Open it with **Open report** in the panel, or open `stages/05_leaderboard/output/report.html` directly. It is a single file that works offline, so you can share it as it is.

| Section | Shows |
|---|---|
| Headline | the winner, then contestants, answers, fastest model, problems, run time, answers you reviewed |
| Overall ranking | score bars, cloud vs local |
| Scores by category | a colour grid of every model × category, and the best model in each |
| Speed | tokens per second; seconds per test |
| Score vs speed | which models are both fast and good |
| Reliability | errors, refusals, heat skips, *ran code* per model |
| GPU temperature | the run's temperature line, with the pause and cut-off limits |
| Hardest tests | the 8 lowest-scoring tests; every test × model folds out |
| Judge vs you | how far your spot-check scores were from the judge's |

Hover any bar or dot for exact numbers. Each chart has a *Data* table under it. Light and dark mode follow your system, and it prints cleanly.

## Judge and human review

The judge is a strong cloud model (`claude-opus-5-5`, set in [_shared/competition.yaml](_shared/competition.yaml); through an API key, or your subscription with one click in the panel). It scores writing and summaries against [rubrics](_shared/rubrics/writing.md) and never sees which model wrote an answer. If the judge model is also a contestant, keep in mind it may favour its own style.

You do not have to check everything. Stage 04 queues about one random judged answer per model per judged category, plus every answer the judge itself was unsure about, up to 30. Open a score file, set `human_score:` (0-10), and your score replaces the judge's. The leaderboard shows how far you and the judge disagree.

## Adding tests

Copy [_templates/test.md](_templates/test.md) to `tests/<category>/<name>/test.md`, write the prompt, the scoring and a reference answer, then run `python _tools/selftest.py`. It fails unless your reference answer scores full marks.

## Good to know

- **Cost:** cloud contestants and the judge bill per token. The 100k-token test alone sends about 100k input tokens per cloud model. Try `--dry-run` and a single category first.
- **Model code runs on your machine** when coding answers are scored: in a temp folder, with a time limit, a memory cap on Linux/macOS, and no API keys in its environment. That is basic isolation, not a sandbox (see rules.md).
- **Claude contestants** are called through the official Anthropic SDK (or Claude Code, for the subscription route) and never fall back to another model. The API judge does fall back if Claude declines to score an answer.
