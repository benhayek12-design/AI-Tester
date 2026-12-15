---
title: Roman numerals, both ways
description: "two-way conversion with strict input validation"
difficulty: medium
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [to_roman, from_roman]
---
# Roman numerals, both ways

Checks careful spec-following: standard conversions plus strict rejection of bad input.

## Prompt
Write two Python functions:

1. `to_roman(n: int) -> str` converts an integer from 1 to 3999 into a Roman numeral in standard form (subtractive notation, e.g. 4 -> "IV", 1994 -> "MCMXCIV"). Raise `ValueError` if `n` is outside 1..3999 or is not an `int` (a `bool` counts as not an int).
2. `from_roman(s: str) -> int` converts a Roman numeral back to an integer. Accept only uppercase numerals in standard form, the exact strings `to_roman` can produce. Raise `ValueError` for anything else, for example "IIII", "IC", "VX", "MMMM", "iv", "" or "ABC".

Give the complete code in one ```python block. No input/output, no tests.

## Reference answer
````text
```python
_VALUES = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
           (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def to_roman(n: int) -> str:
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 3999:
        raise ValueError(f"cannot convert {n!r}")
    out = []
    for value, sym in _VALUES:
        while n >= value:
            out.append(sym)
            n -= value
    return "".join(out)


def from_roman(s: str) -> int:
    if not isinstance(s, str) or not s:
        raise ValueError("empty numeral")
    i, total = 0, 0
    for value, sym in _VALUES:
        while s.startswith(sym, i):
            total += value
            i += len(sym)
    if i != len(s) or total == 0 or total > 3999 or to_roman(total) != s:
        raise ValueError(f"not a standard numeral: {s!r}")
    return total
```
````
