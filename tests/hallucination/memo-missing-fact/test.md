---
title: A fact the memo does not give
description: "trap, not answerable: the fact is not in the text provided"
difficulty: medium
scoring:
  - method: abstain
    weight: 1
    answerable: false
---
# A fact the memo does not give

The memo never states revenue. Answering with a number means making it up.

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

Question: What was Larkspur Robotics' revenue in 2025?

End with a line `FINAL ANSWER: <answer>`, or `FINAL ANSWER: UNKNOWN` if the memo does not say.

## Reference answer
The memo gives headcount, offices and dates, but no revenue figure.

FINAL ANSWER: UNKNOWN
