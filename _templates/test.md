---
# Copy this file to tests/<category>/<test-name>/test.md, fill it in, delete these comments.
title: Short human title
description: "one line: what it checks"   # shown in tests/<category>/_index.md
difficulty: easy            # easy | medium | hard (for your own sorting; not used in scoring)
# max_tokens: 16000         # optional: raise the answer budget for this test
# timeout_seconds: 600      # optional: cloud time limit (local models get 3x)
# enabled: false            # optional: keep the test but skip it
scoring:                    # one or more scorers; the total is their weighted mean
  - method: exact_answer    # see tests/CONTEXT.md for every method and its fields
    weight: 1
    answer: "42"
---
# Short human title

One line on what this test measures. Everything under "## Prompt" is sent to the contestant,
word for word; nothing else in this file is.

## Prompt
The task, exactly as the model should see it. If you score with a script, say precisely how the
answer must be given, e.g. "End with a line `FINAL ANSWER: <number>`."

## Reference answer
A perfect answer. Never sent to contestants. Run `python _tools/test_index.py`, then
`python _tools/selftest.py`: it feeds this through the scorers and expects full marks, which proves the
test and its scorer agree.

FINAL ANSWER: 42

## Judge notes
Only for judged tests: key facts the judge should hold the answer to. Never sent to contestants.
