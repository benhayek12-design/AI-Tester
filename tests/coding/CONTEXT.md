# coding - write working code from a spec

Each test asks for Python functions or a class. The scorer pulls the code out of the reply, runs the test's
`hidden_tests.py` against it in a temporary folder, and scores the share of hidden tests that pass.
Contestants never see the hidden tests.

| Test | What it checks |
|---|---|
| [roman-numerals](roman-numerals/test.md) | two-way conversion with strict input validation |
| [merge-intervals](merge-intervals/test.md) | edge cases: unsorted, touching, nested, empty |
| [lru-cache](lru-cache/test.md) | a data structure with eviction order and speed |

Add a test: copy `../../_templates/test.md`, use `method: unit_tests`, and write `hidden_tests.py` with
`def test_...()` functions that import from `solution`.
