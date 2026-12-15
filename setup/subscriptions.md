# Subscriptions - use your Claude or ChatGPT plan instead of an API key

A Claude or ChatGPT plan does not include API access: the APIs are separate, pay-per-token accounts. To use your
plans instead, AI-Tester drives each company's own command-line app, signed in with your subscription.

| Plan | App to install, then sign in once | Provider in models.yaml |
|---|---|---|
| Claude Pro / Max | Claude Code ([docs](https://code.claude.com/docs)); run `claude` and sign in | `claude_code` |
| ChatGPT Plus / Pro | Codex CLI (`npm install -g @openai/codex`); run `codex login` and choose *Sign in with ChatGPT* | `codex` |

Then in the control panel go to Models, *Add a model*, and press **Add** on the Claude or ChatGPT tile. For the
judge, choose *Claude via your subscription* in Settings.

## How it behaves

- **Each answer is one run of the app**, with the competition's own instructions in place of the app's, in an empty temporary folder.
- **API keys are hidden** from those runs, so they always bill your plan, never the API.
- **Plan limits apply.** At most 2 answers per plan run at once (`max_parallel` in models.yaml to change it). A full round is one answer per test per model, plus about 6 judge calls per contestant when the judge is on your plan. If you hit a limit, the remaining answers are recorded as errors; run again later with *Retry errors* (`--retry-errors`).
- **Claude Code** has its tools switched off completely.
- **Codex** cannot switch its shell off. It runs read-only, with web search off and an instruction not to use tools. If a model runs a command anyway, its answer file records `commands_run` and the leaderboard's *Ran code* column counts it, so you can judge whether that is fair.
- **No first-token time** is reported by either app, so that column stays empty for these models.

## Paying per token instead

`provider: anthropic` with an API key (or `ant auth login` once; if you do that inside Claude Code and it warns that
its own `/login` is expiring, run `/login` first), or `provider: openai` with `OPENAI_API_KEY`. Claude contestants
are called through the official Anthropic SDK and never fall back to another model; the API judge does fall back if
Claude declines to score an answer (`fallbacks:` under `judge:` in `_shared/competition.yaml`).
