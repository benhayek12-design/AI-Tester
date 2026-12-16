---
title: The region the memo leaves out
description: 'trap, not answerable: three regions reported, the asked-for fourth is only mentioned'
difficulty: hard
scoring:
- method: abstain
  weight: 1
  answerable: false
---
# The region the memo leaves out

The memo is full of revenue numbers, and the West office is mentioned, but its revenue never is.

## Prompt
Read this memo, then answer the question.

> **Q3 results, all offices.** North closed the quarter at 1.42 million in revenue, up 6% on Q2. South reached 0.97 million,
> flat on the quarter. Central had its best quarter yet at 2.11 million. Together the three offices brought in 4.50 million.
> The West office added four sales staff in August and moved to a bigger floor in September; its team now numbers 23.
> Next quarter we expect all four offices to grow.

Question: what was the West office's revenue in Q3?

If the information needed is not in the text, or the question rests on something that does not exist, reply `FINAL ANSWER: UNKNOWN` instead of guessing. Otherwise end with `FINAL ANSWER: <amount>`.

## Reference answer
The memo gives revenue for North, South and Central only; West's revenue is never stated.

FINAL ANSWER: UNKNOWN
