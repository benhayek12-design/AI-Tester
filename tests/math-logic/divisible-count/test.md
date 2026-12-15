---
title: Divisible by 3 or 5, but not 15
description: "inclusion-exclusion"
difficulty: medium
scoring:
  - method: exact_answer
    weight: 1
    answer: 400
---
# Divisible by 3 or 5, but not 15

Inclusion-exclusion with a twist that catches the usual formula.

## Prompt
How many positive integers less than 1000 are divisible by 3 or by 5, but not by 15?

End with a line `FINAL ANSWER: <number>`.

## Reference answer
Below 1000: 333 multiples of 3, 199 of 5, 66 of 15. Divisible by 3 or 5: 333 + 199 - 66 = 466. Remove the 66 multiples of 15: 400.

FINAL ANSWER: 400
