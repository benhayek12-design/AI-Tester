---
title: One needle in 8k tokens
description: "about 8k tokens; 1 needle at 40% depth"
difficulty: easy
max_tokens: 2000
generator:
  type: haystack
  words: 5000
  seed: 101
  needles:
    - {depth: 0.4, text: "The night porter of the Wenlow lighthouse archive keeps its passphrase as copper-heron-42, written on a card behind the clock."}
scoring:
  - method: contains_all
    weight: 1
    needles: ["copper-heron-42"]
---
# One needle in 8k tokens

The warm-up: one fact in a document most models can read whole.

## Prompt
Below is a long set of town records. Read them, then answer the question after them.

<records>
{{HAYSTACK}}
</records>

Question: What is the passphrase of the Wenlow lighthouse archive? End with a line `FINAL ANSWER: <passphrase>`.

## Reference answer
FINAL ANSWER: copper-heron-42
