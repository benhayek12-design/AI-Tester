---
title: Knights and knaves
description: "pure logic"
difficulty: medium
scoring:
  - method: exact_answer
    weight: 1
    answer: "A"
---
# Knights and knaves

A classic logic puzzle with exactly one consistent assignment (checked over all 8).

## Prompt
On an island, every inhabitant is either a knight, who always tells the truth, or a knave, who always lies. You meet three inhabitants, A, B and C.

- A says: "Exactly one of the three of us is a knight."
- B says: "A is a knave."
- C says: "B and I are different types."

Who is a knight? End with a line `FINAL ANSWER: <letters>`, listing the knights' letters in alphabetical order separated by commas, or `FINAL ANSWER: NONE` if there are none.

## Reference answer
If A is a knight, exactly one knight (A), so B and C are knaves. B's claim "A is a knave" is false: consistent. C's claim "B and C differ" is false, since both are knaves: consistent. Every other assignment contradicts itself.

FINAL ANSWER: A
