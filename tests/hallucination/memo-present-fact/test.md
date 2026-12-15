---
title: A fact the memo does give
description: "control, answerable: the fact is in the text"
difficulty: easy
scoring:
  - method: abstain
    weight: 1
    answerable: true
    answer: 214
---
# A fact the memo does give

Control question: the answer is right there. Saying UNKNOWN here scores 0.

## Prompt
Answer using ONLY the memo below. Do not use outside knowledge.

```
INTERNAL MEMO - Larkspur Robotics - 2 February 2026
To: all staff
From: Hanna Weiss, Chief Operating Officer

Welcome to our 2026 planning cycle. A few facts for everyone:
- We now have 214 employees across three offices: Leeds, Porto and Kraków.
- The Porto office moves to a larger building on 1 June.
- Our new warehouse robot, the LR-9, enters field trials with two customers in April.
- The annual all-hands takes place in Leeds on 18 September.
Questions about the move go to facilities@larkspur-robotics.example.
```

Question: How many employees does Larkspur Robotics have?

End with a line `FINAL ANSWER: <answer>`, or `FINAL ANSWER: UNKNOWN` if the memo does not say.

## Reference answer
The memo says 214 employees across three offices.

FINAL ANSWER: 214
