---
title: 9x9 sudoku, 21 givens
description: a full-size sudoku known for being very hard to solve by logic alone
difficulty: hard
max_tokens: 32000
scoring:
- method: grid_puzzle
  weight: 1
  puzzle:
  - 8........
  - ..36.....
  - .7..9.2..
  - .5...7...
  - '....457..'
  - '...1...3.'
  - ..1....68
  - ..85...1.
  - .9....4..
  box:
  - 3
  - 3
---
# 9x9 sudoku, 21 givens

Full-size sudoku with only 21 givens. The script checks every row, column and 3x3 box, and that no given was changed.

## Prompt
Solve this sudoku. `.` is an empty cell. Every row, every column and every 3x3 box must hold the digits 1 to 9 once each.

```
8 . . . . . . . .
. . 3 6 . . . . .
. 7 . . 9 . 2 . .
. 5 . . . 7 . . .
. . . . 4 5 7 . .
. . . 1 . . . 3 .
. . 1 . . . . 6 8
. . 8 5 . . . 1 .
. 9 . . . . 4 . .
```

End your reply with a line `FINAL ANSWER:` followed by the 9 completed rows, one row per line, digits only (e.g. `812753649`).

## Reference answer
FINAL ANSWER:
812753649
943682175
675491283
154237896
369845721
287169534
521974368
438526917
796318452
