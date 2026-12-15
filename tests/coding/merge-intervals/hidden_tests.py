import random

from solution import merge_intervals


def _m(x):
    return [tuple(p) for p in merge_intervals(x)]


def test_empty():
    assert _m([]) == []


def test_single():
    assert _m([(2, 5)]) == [(2, 5)]


def test_overlap_unsorted():
    assert _m([(8, 10), (1, 3), (2, 6), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]


def test_touching_merges():
    assert _m([(1, 3), (3, 5)]) == [(1, 5)]


def test_adjacent_does_not_merge():
    assert _m([(1, 2), (3, 4)]) == [(1, 2), (3, 4)]


def test_nested():
    assert _m([(1, 10), (2, 3), (4, 8)]) == [(1, 10)]


def test_lists_and_negatives():
    assert _m([[-5, -1], [-2, 0], [7, 7]]) == [(-5, 0), (7, 7)]


def test_input_not_modified():
    data = [(5, 6), (1, 2), (2, 3)]
    copy = list(data)
    merge_intervals(data)
    assert data == copy


def test_returns_tuples():
    out = merge_intervals([[1, 2]])
    assert isinstance(out, list) and isinstance(out[0], tuple)


def test_random_against_brute_force():
    rng = random.Random(3)
    for _ in range(300):
        items = []
        for _ in range(rng.randint(0, 12)):
            a = rng.randint(-20, 20)
            items.append((a, a + rng.randint(0, 6)))
        covered = set()
        for a, b in items:
            covered.update(x / 2 for x in range(2 * a, 2 * b + 1))
        expect = []
        for a, b in sorted(items):
            if expect and a <= expect[-1][1]:
                expect[-1] = (expect[-1][0], max(expect[-1][1], b))
            else:
                expect.append((a, b))
        assert _m(items) == expect
