---
title: Large maze with loops
description: 17x33 maze with several routes; shortest is 66 moves
difficulty: hard
max_tokens: 32000
scoring:
- method: maze
  weight: 1
  grid:
  - '#################################'
  - '#S......#.......#.....#.........#'
  - '##.####.#.#.###.#.###.#####.#####'
  - '#...#.#.#.#...#.#.#.#...........#'
  - '#.#.#.#.###.#.#.#.#.#.#####.#.#.#'
  - '#.#...#...#.#.#.#.#...#.....#...#'
  - '#.#######.###.#.#.#####.###.#.#.#'
  - '#.#.....#.....#.#.....#.#.#.#.#.#'
  - '#.#.#.#########.#.###.#.#.#.#.#.#'
  - '#.#.#.........#.#.#.#.....#...#.#'
  - '#.#.#########.#.#.#.###########.#'
  - '#.#.....#...#.#.#.....#...#...#.#'
  - '#.###.#.#.#.#.#.#.#####.#.#.#.#.#'
  - '#...#.#...#...#.#.#.....#...#.#.#'
  - '#.###.#.#######.###.#########.#.#'
  - '#.....#.............#..........G#'
  - '#################################'
---
# Large maze with loops

A big maze with loops, so the first route found is usually not the shortest. A shortest path scores 100, any longer valid path 80.

## Prompt
Find a path from `S` to `G` in this maze. `#` is a wall, `.` is open floor. Each move goes one cell up, down, left or right.

```
#################################
#S......#.......#.....#.........#
##.####.#.#.###.#.###.#####.#####
#...#.#.#.#...#.#.#.#...........#
#.#.#.#.###.#.#.#.#.#.#####.#.#.#
#.#...#...#.#.#.#.#...#.....#...#
#.#######.###.#.#.#####.###.#.#.#
#.#.....#.....#.#.....#.#.#.#.#.#
#.#.#.#########.#.###.#.#.#.#.#.#
#.#.#.........#.#.#.#.....#...#.#
#.#.#########.#.#.#.###########.#
#.#.....#...#.#.#.....#...#...#.#
#.###.#.#.#.#.#.#.#####.#.#.#.#.#
#...#.#...#...#.#.#.....#...#.#.#
#.###.#.#######.###.#########.#.#
#.....#.............#..........G#
#################################
```

Give the moves as letters `U`, `D`, `L`, `R`. A shortest path scores full marks; a longer valid path scores less.
End your reply with a line `FINAL ANSWER: <moves>`, for example `FINAL ANSWER: RRDDL`.

## Reference answer
FINAL ANSWER: RDDLDDDDDDDDDDDDRRRRUUUURRDDDDRRRRRRRRRRRRUURRRRUURRDDRRUURRDDDDRR
