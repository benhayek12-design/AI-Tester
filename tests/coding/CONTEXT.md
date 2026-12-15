# coding - write working code from a spec

Each test asks for Python functions or a class. The scorer pulls the code out of the reply, runs the test's
`hidden_tests.py` against it in a temporary folder, and scores the share of hidden tests that pass.
Contestants never see the hidden tests.

Every test here, with what it checks and how it is scored: [_index.md](_index.md) (generated).

Add a test: copy [the template](../../_templates/test.md), use `method: unit_tests`, and write `hidden_tests.py` with
`def test_...()` functions that import from `solution`.
