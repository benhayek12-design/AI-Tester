---
title: LRU cache
description: "a data structure with eviction order and speed"
difficulty: medium
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [LRUCache]
---
# LRU cache

Checks a small data structure: eviction order, updates, and constant-time operations.

## Prompt
Write a Python class `LRUCache`:

- `LRUCache(capacity)` makes an empty cache holding at most `capacity` items. Raise `ValueError` if `capacity` is less than 1.
- `get(key)` returns the value for `key`, or `-1` if it is not in the cache. A successful `get` makes the key the most recently used.
- `put(key, value)` inserts or updates a key and makes it the most recently used. If inserting a new key makes the cache exceed its capacity, first remove the least recently used key.
- `len(cache)` returns the number of items stored.

`get` and `put` must run in O(1) average time: a test does 200,000 operations on a cache of 50,000 items and must finish within a few seconds.

Give the complete code in one ```python block. No input/output, no tests.

## Reference answer
````text
```python
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._data = OrderedDict()

    def get(self, key):
        if key not in self._data:
            return -1
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key, value):
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = value
        if len(self._data) > self.capacity:
            self._data.popitem(last=False)

    def __len__(self):
        return len(self._data)
```
````
