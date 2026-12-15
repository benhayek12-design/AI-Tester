# long-context - find facts buried in a very long document

Each prompt is built at run time by [generators.py](generators.py), which lives beside these tests: thousands of sentences of plausible town records
(same seed, same text, every run) with one or more "needles" hidden at set depths. The scorer checks the final
answer contains each needle's key fact.

Every test here, with what it checks and how it is scored: [_index.md](_index.md) (generated).

Local models get a context window sized for each test automatically (see [local models](../../setup/local-models.md));
the answer file records a `context_warning` if a test may not fit the model's maximum. Cloud models: the 100k test costs about 100k input tokens per model.
