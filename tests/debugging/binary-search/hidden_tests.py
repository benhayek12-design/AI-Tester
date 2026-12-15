import bisect
import random

from solution import find_first


def test_found_first_of_duplicates():
    assert find_first([1, 2, 2, 2, 3], 2) == 1


def test_found_single():
    assert find_first([1, 3, 5, 7], 7) == 3
    assert find_first([1, 3, 5, 7], 1) == 0


def test_missing_middle():
    assert find_first([1, 3, 5, 7], 4) == -1


def test_missing_above_all():
    assert find_first([1, 3, 5], 9) == -1


def test_missing_below_all():
    assert find_first([4, 5], 1) == -1


def test_empty():
    assert find_first([], 3) == -1


def test_random_against_bisect():
    rng = random.Random(5)
    for _ in range(500):
        nums = sorted(rng.randint(0, 30) for _ in range(rng.randint(0, 40)))
        t = rng.randint(-2, 32)
        i = bisect.bisect_left(nums, t)
        expect = i if i < len(nums) and nums[i] == t else -1
        assert find_first(nums, t) == expect


def test_large_is_fast():
    nums = list(range(0, 2_000_000, 2))
    assert find_first(nums, 1_999_998) == 999_999
    assert find_first(nums, 1_999_999) == -1
