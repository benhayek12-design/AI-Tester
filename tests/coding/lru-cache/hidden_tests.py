import time

from solution import LRUCache


def test_basic_get_put():
    c = LRUCache(2)
    c.put(1, "a")
    c.put(2, "b")
    assert c.get(1) == "a"
    assert c.get(3) == -1


def test_evicts_least_recently_used():
    c = LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    c.get(1)          # 2 is now least recent
    c.put(3, 3)
    assert c.get(2) == -1
    assert c.get(1) == 1 and c.get(3) == 3


def test_update_refreshes_and_does_not_grow():
    c = LRUCache(2)
    c.put("x", 1)
    c.put("y", 2)
    c.put("x", 10)    # update: x most recent, size still 2
    assert len(c) == 2
    c.put("z", 3)
    assert c.get("y") == -1
    assert c.get("x") == 10


def test_capacity_one():
    c = LRUCache(1)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == -1 and c.get(2) == 2 and len(c) == 1


def test_bad_capacity():
    for bad in (0, -3):
        try:
            LRUCache(bad)
        except ValueError:
            continue
        raise AssertionError(f"capacity {bad} accepted")


def test_len_counts_items():
    c = LRUCache(5)
    assert len(c) == 0
    for i in range(3):
        c.put(i, i)
    assert len(c) == 3


def test_speed():
    c = LRUCache(50_000)
    t0 = time.perf_counter()
    for i in range(100_000):
        c.put(i, i)
    for i in range(100_000):
        c.get(i)
    assert time.perf_counter() - t0 < 4.0
    assert len(c) == 50_000 and c.get(49_999) == -1 and c.get(99_999) == 99_999
