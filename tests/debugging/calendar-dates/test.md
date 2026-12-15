---
title: Fix the calendar helpers
description: "planted bugs: leap-year rule, off-by-one month lookup"
difficulty: medium
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [is_leap, days_in_month, day_of_year]
---
# Fix the calendar helpers

Two planted bugs: an incomplete leap-year rule and an off-by-one list index.

## Prompt
These Gregorian-calendar helpers have bugs. Find and fix them. Keep the function names and signatures, and do not import `datetime` or `calendar`: fix the logic itself.

```python
def is_leap(year):
    """True if year is a leap year in the Gregorian calendar."""
    return year % 4 == 0


def days_in_month(year, month):
    """Number of days in month (1-12) of year."""
    days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if month == 2 and is_leap(year):
        return 29
    return days[month]


def day_of_year(year, month, day):
    """1 for January 1st, up to 365 or 366 for December 31st."""
    total = 0
    for m in range(1, month):
        total += days_in_month(year, m)
    return total + day
```

Reply with a one-line note per bug, then the complete fixed code in one ```python block.

## Reference answer
````text
- Leap years skip centuries unless divisible by 400 (1900 no, 2000 yes).
- `days[month]` is off by one for a 1-based month: use `days[month - 1]`.

```python
def is_leap(year):
    """True if year is a leap year in the Gregorian calendar."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    """Number of days in month (1-12) of year."""
    days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if month == 2 and is_leap(year):
        return 29
    return days[month - 1]


def day_of_year(year, month, day):
    """1 for January 1st, up to 365 or 366 for December 31st."""
    total = 0
    for m in range(1, month):
        total += days_in_month(year, m)
    return total + day
```
````
