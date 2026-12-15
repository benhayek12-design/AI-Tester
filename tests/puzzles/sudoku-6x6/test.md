---
title: 6x6 sudoku
description: "rows, columns and 2x3 boxes; givens unchanged"
difficulty: hard
scoring:
  - method: grid_puzzle
    weight: 1
    box: [2, 3]
    puzzle:
      - "...41."
      - ".....6"
      - "..1.5."
      - "5.6..2"
      - ".....4"
      - "2.5..."
---
# 6x6 sudoku

Constraint satisfaction with 11 givens and one solution (checked with a solver).

## Prompt
Solve this 6x6 sudoku. Each row, each column and each of the six 2x3 boxes (2 rows tall, 3 columns wide) must contain the digits 1 to 6 exactly once. A `.` is an empty cell.

```
. . . | 4 1 .
. . . | . . 6
------+------
. . 1 | . 5 .
5 . 6 | . . 2
------+------
. . . | . . 4
2 . 5 | . . .
```

End with the line `FINAL ANSWER:` followed by the solved grid: six lines of six digits, e.g.
FINAL ANSWER:
123456
...

## Reference answer
FINAL ANSWER:
362415
154236
421653
536142
613524
245361
