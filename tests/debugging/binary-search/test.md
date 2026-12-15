---
title: Fix the binary search
description: "planted bugs: infinite loop, index out of range on empty or missing"
difficulty: easy
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [find_first]
---
# Fix the binary search

Two planted bugs: the loop can run forever, and the last line can index past the end.

## Prompt
This function should return the index of the FIRST occurrence of `target` in the sorted list `nums`, or -1 if it is absent, in O(log n) time. It has bugs. Find and fix them, keeping the same function name and behaviour described in the docstring.

```python
def find_first(nums, target):
    """Return the index of the first occurrence of target in sorted list nums, or -1."""
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid
        else:
            hi = mid
    if nums[lo] == target:
        return lo
    return -1
```

Reply with a one-line note per bug, then the complete fixed code in one ```python block.

## Reference answer
````text
- `lo = mid` never moves past `mid`, so the loop can spin forever: it must be `lo = mid + 1`.
- After the loop `lo` can equal `len(nums)` (target bigger than everything, or an empty list), so `nums[lo]` must be guarded.

```python
def find_first(nums, target):
    """Return the index of the first occurrence of target in sorted list nums, or -1."""
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(nums) and nums[lo] == target:
        return lo
    return -1
```
````
