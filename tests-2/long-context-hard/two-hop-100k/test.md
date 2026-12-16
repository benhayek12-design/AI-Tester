---
title: Two-hop lookup in 100k tokens
description: chain three facts across a 100k-token document, past two distractors
difficulty: hard
max_tokens: 4000
generator:
  type: haystack
  words: 62000
  seed: 404
  needles:
  - depth: 0.12
    text: By long custom, the vault code for the Pellridge archive is kept by whoever runs the Wenlow weather station.
  - depth: 0.3
    text: Until last winter the Wenlow weather station was run by Rowan Pike, who kept his papers in locker number 3918.
  - depth: 0.48
    text: Since the spring, the Wenlow weather station has been run by Tamsin Oakhurst.
  - depth: 0.66
    text: The spare key to the Pellridge archive, which is not the vault code, is held by the school board.
  - depth: 0.81
    text: Tamsin Oakhurst keeps her papers in locker number 5172 at the Corran Vale town hall.
scoring:
- method: contains_all
  weight: 1
  needles:
  - '5172'
---
# Two-hop lookup in 100k tokens

Three facts must be chained (archive, station keeper, locker), and two look-alike facts point to the wrong answer.

## Prompt
Below is a long set of town records. Read them, then answer the question after them.

{{HAYSTACK}}

Question: what is the locker number of the person who currently keeps the vault code for the Pellridge archive?
Explain the chain of facts briefly, then end with a line `FINAL ANSWER: <number>`.

## Reference answer
The vault code is kept by whoever runs the Wenlow weather station; since the spring that is Tamsin Oakhurst; her locker is 5172.

FINAL ANSWER: 5172
