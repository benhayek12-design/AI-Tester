# long-context - find facts buried in a very long document

Each prompt is built at run time by `_tools/generators.py`: thousands of sentences of plausible town records
(same seed, same text, every run) with one or more "needles" hidden at set depths. The scorer checks the final
answer contains each needle's key fact.

| Test | Size | Needles |
|---|---|---|
| [needle-8k](needle-8k/test.md) | about 8k tokens | 1, at 40% depth |
| [three-needles-32k](three-needles-32k/test.md) | about 32k tokens | 3, at 15%, 55%, 85% |
| [needle-100k](needle-100k/test.md) | about 100k tokens | 1, at 62% |

Local models: set `options: {num_ctx: ...}` in `_shared/models.yaml` large enough (see the comment there), or the
start of the prompt is cut off and the model fails for a reason that is not its own. The answer file records a
warning when that happens. Cloud models: the 100k test costs about 100k input tokens per model.
