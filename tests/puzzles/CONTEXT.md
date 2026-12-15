# puzzles - search and constraint problems, checked by simulation

A script replays each answer: it walks the maze, checks every ladder step, validates the whole sudoku grid.
Any correct solution scores; a valid but longer route scores a little less than a shortest one.

| Test | Checked by |
|---|---|
| [maze](maze/test.md) | walking the moves; 100 for a shortest path, 80 for a longer valid one |
| [word-ladder](word-ladder/test.md) | every step one letter, every word allowed; 100 shortest, 70 longer |
| [sudoku-6x6](sudoku-6x6/test.md) | rows, columns and 2x3 boxes; givens unchanged |
| [logic-grid](logic-grid/test.md) | exact answer (puzzle has one solution, checked over all 13,824 arrangements) |
