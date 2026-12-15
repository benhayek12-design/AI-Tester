---
title: When do the trains meet?
description: "multi-step rates and times"
difficulty: easy
scoring:
  - method: exact_answer
    weight: 1
    answer: "11:33"
    contains: true
---
# When do the trains meet?

A head start changes the set-up: the solver must handle the hour before the second train leaves.

## Prompt
Train A leaves city X at 09:00, travelling towards city Y at a constant 80 km/h. Cities X and Y are 360 km apart on the same straight track. Train B leaves city Y at 10:00, travelling towards city X at a constant 100 km/h.

At what time do the two trains meet? Give the time on a 24-hour clock, rounded down to the whole minute, and end with a line `FINAL ANSWER: HH:MM`.

## Reference answer
By 10:00 train A has covered 80 km, leaving 280 km. Closing speed 180 km/h: 280 / 180 h = 1 h 33 min 20 s.

FINAL ANSWER: 11:33
