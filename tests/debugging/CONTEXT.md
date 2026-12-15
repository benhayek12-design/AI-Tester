# debugging - find and fix the bugs in given code

Each test hands over broken code and its intended behaviour. The contestant returns the fixed code; the scorer
runs `hidden_tests.py` against it, like the coding tests. Bugs are planted on purpose; the docstrings are the spec.

| Test | Planted bugs |
|---|---|
| [binary-search](binary-search/test.md) | infinite loop, index out of range on empty or missing |
| [invoice-total](invoice-total/test.md) | mutable default argument, wrong discount maths, unreachable branch |
| [calendar-dates](calendar-dates/test.md) | leap-year rule, off-by-one month lookup |
