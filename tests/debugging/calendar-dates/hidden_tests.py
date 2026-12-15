import datetime

from solution import day_of_year, days_in_month, is_leap


def test_leap_rule():
    assert [is_leap(y) for y in (1900, 2000, 2023, 2024, 2100, 2400)] == [False, True, False, True, False, True]


def test_days_in_month_all():
    assert [days_in_month(2023, m) for m in range(1, 13)] == [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def test_february():
    assert days_in_month(2024, 2) == 29
    assert days_in_month(1900, 2) == 28
    assert days_in_month(2000, 2) == 29


def test_day_of_year_examples():
    assert day_of_year(2023, 1, 1) == 1
    assert day_of_year(2023, 3, 1) == 60
    assert day_of_year(2024, 3, 1) == 61
    assert day_of_year(2024, 12, 31) == 366


def test_day_of_year_against_datetime():
    d = datetime.date(1896, 1, 1)
    while d.year < 1905:
        assert day_of_year(d.year, d.month, d.day) == d.timetuple().tm_yday, d
        d += datetime.timedelta(days=3)
