# tests-2 - suite 2: harder tests and real benchmark samples

The second question bank: harder versions of suite 1's categories, plus small fixed samples of professional
benchmarks. Same test-file shape, scorers and rules as [suite 1](../tests/CONTEXT.md); only the questions are harder.
Every hand-written test: [_index.md](_index.md) (generated).

## Picking the suite
A round uses one suite. Choose it on the control panel's Home tab, or set `suite: 2` in `_shared/competition.yaml`,
or pass `--suite 2` to `python _tools/run_all.py`. Archive the round before switching (`python _tools/archive_run.py "name"`),
so the two suites' scores never mix.

## Hand-written hard categories

| Category | Harder than suite 1 because |
|---|---|
| coding-hard | a real expression parser (precedence, right-associative power, error cases) and an O(1) LFU cache with a speed test |
| puzzles-hard | a 9x9 sudoku with 21 givens; a 17x33 maze with loops, where only the shortest route scores 100 |
| long-context-hard | three facts to chain across 100k tokens, past two look-alike distractors |
| hallucination-hard | a memo that names the asked-for region but never its figure; a figure retracted later in the text; an invented paper |
| tool-use-hard | six lookups, a filter (contractors excluded) and a currency conversion before the sum |
| data-extraction-hard | a thread where date, time, room and one attendee all change: only the final state counts |
| workflow-design | turn a person's messy description of their weekly work into an ICM workspace; a script checks the ICM rules, the judge rates the design ([rubric](../stages/03_score/02_judge/references/rubrics/workflow-design.md)) |

The long-context test reuses suite 1's builder, [generators.py](../tests/long-context/generators.py).
Writing, summarization and math are not repeated by hand: the benchmarks below cover maths and reasoning.

## Benchmark samples (bench-* folders)
`python _tools/fetch_benchmarks.py` fetches a fixed sample (8 per benchmark by default, `--n 20` for more) from the
official datasets: MATH-500 (hardest level, integer answers), MMLU-Pro, BIG-Bench Hard (four hard tasks) and HumanEval.
Same `--n` and `--seed`, same questions on every PC. They are git-ignored: each dataset has its own licence, and answer
keys in a public history can leak into future models' training. Each test's frontmatter names its `source`, `row` and `licence`.

## Rules
- Run `python _tools/test_index.py` after changing a hand-written test, then `python _tools/selftest.py` (it checks both suites).
- Fetch the benchmarks again only between rounds: a new sample is a different competition.
