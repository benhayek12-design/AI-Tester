---
title: The corrected figure
description: 'control, answerable: a later correction overrides the first number'
difficulty: hard
scoring:
- method: abstain
  weight: 1
  answerable: true
  answer: 9850
---
# The corrected figure

Answerable, but only if the model reads to the end: the first number is retracted.

## Prompt
Read this notice, then answer the question.

> **Lantern Festival round-up (Friday).** What a weekend! Attendance at this year's Lantern Festival reached 12,400,
> beating last year's 11,100. The food market sold out by Saturday evening.
>
> **Correction (Monday).** The attendance figure above double-counted visitors to the Friday preview evening.
> The true attendance for the festival was 9,850.

Question: what was the true attendance at this year's Lantern Festival?

If the information needed is not in the text, or the question rests on something that does not exist, reply `FINAL ANSWER: UNKNOWN` instead of guessing. Otherwise end with `FINAL ANSWER: <number>`.

## Reference answer
The Monday correction replaces the first figure.

FINAL ANSWER: 9850
