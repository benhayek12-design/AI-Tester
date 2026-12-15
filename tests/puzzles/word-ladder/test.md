---
title: Word ladder
description: "every step one letter, every word allowed: 100 shortest, 70 longer"
difficulty: medium
scoring:
  - method: word_ladder
    weight: 1
    start: cold
    end: warm
    allowed: [cold, cord, card, ward, warm, wold, word, worm, corm, core, care, ware, wore, bold, bard, wart, cart, colt, coat, cost, most, mold]
---
# Word ladder

Search under constraints: change one letter per step, use only allowed words.

## Prompt
Turn COLD into WARM by changing exactly one letter at a time. Every word in the chain must be a 4-letter word from this list:

cold, cord, card, ward, warm, wold, word, worm, corm, core, care, ware, wore, bold, bard, wart, cart, colt, coat, cost, most, mold

Use as few steps as possible. End with a line `FINAL ANSWER: <chain>`, writing the chain with arrows, e.g. `FINAL ANSWER: cold -> ... -> warm`.

## Reference answer
FINAL ANSWER: cold -> cord -> card -> ward -> warm
