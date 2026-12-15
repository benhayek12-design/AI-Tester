---
title: One needle in 100k tokens
description: "about 100k tokens; 1 needle at 62% depth"
difficulty: hard
max_tokens: 2000
timeout_seconds: 900
generator:
  type: haystack
  words: 62000
  seed: 303
  needles:
    - {depth: 0.62, text: "For the record, the access code to the Thornbury observatory dome was changed to 5512-QX."}
scoring:
  - method: contains_all
    weight: 1
    needles: ["5512-QX"]
---
# One needle in 100k tokens

The stress test. Many local setups cannot hold this much text at once.

## Prompt
Below is a very long set of town records. Read them, then answer the question after them.

<records>
{{HAYSTACK}}
</records>

Question: What is the access code to the Thornbury observatory dome? End with a line `FINAL ANSWER: <code>`.

## Reference answer
FINAL ANSWER: 5512-QX
