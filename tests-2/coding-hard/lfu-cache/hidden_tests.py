import random
import time

from solution import LFUCache


def test_classic_sequence():
    c = LFUCache(2)
    c.put(1, 1); c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)            # evicts 2: used once, key 1 used twice
    assert c.get(2) == -1
    assert c.get(3) == 3
    c.put(4, 4)            # keys 1 and 3 both used twice: evict the least recently used, 1
    assert c.get(1) == -1
    assert c.get(3) == 3
    assert c.get(4) == 4


def test_update_counts_as_use():
    c = LFUCache(2)
    c.put("a", 1); c.put("b", 2)
    c.put("a", 10)         # a now used twice
    c.put("c", 3)          # evicts b
    assert c.get("b") == -1
    assert c.get("a") == 10
    assert c.get("c") == 3


def test_ties_go_to_least_recent():
    c = LFUCache(3)
    c.put(1, "x"); c.put(2, "y"); c.put(3, "z")
    c.put(4, "w")          # all used once: evict the oldest, 1
    assert c.get(1) == -1
    assert [c.get(k) for k in (2, 3, 4)] == ["y", "z", "w"]


def test_capacity_zero():
    c = LFUCache(0)
    c.put(1, 1)
    assert c.get(1) == -1


def test_missing_key_does_not_change_anything():
    c = LFUCache(1)
    c.put(1, "one")
    assert c.get(2) == -1
    assert c.get(1) == "one"


def test_fast():
    rng = random.Random(5)
    c = LFUCache(1000)
    t0 = time.perf_counter()
    for i in range(200000):
        k = rng.randrange(3000)
        if i % 3:
            c.get(k)
        else:
            c.put(k, i)
    assert time.perf_counter() - t0 < 4.0
