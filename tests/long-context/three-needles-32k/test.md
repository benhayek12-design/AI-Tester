---
title: Three needles in 32k tokens
description: "about 32k tokens; 3 needles at 15%, 55%, 85% depth"
difficulty: medium
max_tokens: 2000
generator:
  type: haystack
  words: 20000
  seed: 202
  needles:
    - {depth: 0.15, text: "Inspector Ilse Hale of the Dunmore constabulary wears badge number 4471."}
    - {depth: 0.55, text: "Since the new timetable, the first Brackwater ferry of the day departs at 06:40 sharp."}
    - {depth: 0.85, text: "The master of the Pellridge bell foundry is a woman named Odile Marchetti."}
scoring:
  - method: contains_all
    weight: 1
    needles: ["4471", "06:40", "Odile Marchetti"]
---
# Three needles in 32k tokens

Three facts spread through the document; each one found is worth a third.

## Prompt
Below is a long set of town records. Read them, then answer the questions after them.

<records>
{{HAYSTACK}}
</records>

Questions:
1. What is Inspector Hale's badge number?
2. At what time does the first Brackwater ferry of the day depart?
3. Who is the master of the Pellridge bell foundry?

End with a line `FINAL ANSWER: <badge number>; <time>; <full name>`.

## Reference answer
FINAL ANSWER: 4471; 06:40; Odile Marchetti
