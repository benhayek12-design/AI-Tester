---
title: Text maze
description: "walk the moves: 100 for a shortest path, 80 for a longer valid one"
difficulty: medium
scoring:
  - method: maze
    weight: 1
    grid:
      - "#########"
      - "#S..#...#"
      - "#.#.#.#.#"
      - "#.#...#.#"
      - "#.#####.#"
      - "#...#...#"
      - "###.#.#.#"
      - "#.#...#G#"
      - "#########"
---
# Text maze

Spatial reasoning over a character grid. Two different shortest paths exist (16 moves each).

## Prompt
Here is a maze. `#` is a wall, `.` is open floor, `S` is the start and `G` is the goal. You can move one square at a time: U (up), D (down), L (left), R (right). You cannot move into walls.

```
#########
#S..#...#
#.#.#.#.#
#.#...#.#
#.#####.#
#...#...#
###.#.#.#
#.#...#G#
#########
```

Find the shortest path from S to G. End with a line `FINAL ANSWER: <moves>`, writing the moves as one string of letters, e.g. `FINAL ANSWER: RRDDL`.

## Reference answer
FINAL ANSWER: DDDDRRDDRRUURRDD
