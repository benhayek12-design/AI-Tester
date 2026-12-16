---
title: LFU cache
description: least-frequently-used eviction with least-recent tie-break, O(1) per call
difficulty: hard
scoring:
- method: unit_tests
  weight: 1
  tests_file: hidden_tests.py
  requires:
  - LFUCache
  per_test_seconds: 10
---
# LFU cache

Harder than LRU: frequency counts, a tie-break on recency, updates that count as uses, and a speed test.

## Prompt
Write a Python class `LFUCache`:

- `LFUCache(capacity)` makes an empty cache holding at most `capacity` keys.
- `get(key)` returns the value, or `-1` if the key is missing. A successful get counts as one use of the key.
- `put(key, value)` inserts or updates. Updating an existing key counts as one use of it.
- When a new key arrives and the cache is full, first evict the key used the fewest times. If several keys tie,
  evict the one whose last use is oldest. A newly inserted key starts with one use.
- With capacity 0, `put` stores nothing.
- `get` and `put` must be O(1) on average: 200,000 mixed calls must finish in well under 4 seconds.

Reply with the code in one ```python block.

## Reference answer
```python
from collections import OrderedDict, defaultdict


class LFUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.values = {}
        self.freq = {}
        self.buckets = defaultdict(OrderedDict)
        self.min_freq = 0

    def _touch(self, key):
        f = self.freq[key]
        del self.buckets[f][key]
        if not self.buckets[f]:
            del self.buckets[f]
            if self.min_freq == f:
                self.min_freq = f + 1
        self.freq[key] = f + 1
        self.buckets[f + 1][key] = None

    def get(self, key):
        if key not in self.values:
            return -1
        self._touch(key)
        return self.values[key]

    def put(self, key, value):
        if self.capacity <= 0:
            return
        if key in self.values:
            self.values[key] = value
            self._touch(key)
            return
        if len(self.values) >= self.capacity:
            old, _ = self.buckets[self.min_freq].popitem(last=False)
            if not self.buckets[self.min_freq]:
                del self.buckets[self.min_freq]
            del self.values[old], self.freq[old]
        self.values[key] = value
        self.freq[key] = 1
        self.buckets[1][key] = None
        self.min_freq = 1
```
