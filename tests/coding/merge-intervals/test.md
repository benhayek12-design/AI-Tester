---
title: Merge intervals
description: "edge cases: unsorted, touching, nested, empty"
difficulty: easy
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [merge_intervals]
---
# Merge intervals

Checks a classic algorithm and its edge cases.

## Prompt
Write a Python function `merge_intervals(intervals)`.

- `intervals` is a list of pairs `(start, end)` of integers with `start <= end`, in any order. Pairs may be tuples or lists.
- Merge every set of intervals that overlap or touch. Touching means one ends exactly where the next starts: `(1, 3)` and `(3, 5)` become `(1, 5)`. `(1, 2)` and `(3, 4)` do not touch and stay separate.
- Return a new list of tuples, sorted by start. Do not modify the input list. An empty input returns `[]`.

Give the complete code in one ```python block. No input/output, no tests.

## Reference answer
````text
```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted((tuple(i) for i in intervals), key=lambda p: p[0]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged
```
````
