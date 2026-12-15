# tests - the question bank, one folder per test

A shelf: every test is `tests/<category>/<test-name>/test.md`, copied from [the template](../_templates/test.md),
plus any files its scorer needs (`hidden_tests.py` for code). Stage 02 sends each test's `## Prompt` to every
contestant; stage 03 scores the answer with the scorers listed in its frontmatter.

| Category | Scored by | Tests |
|---|---|---|
| [coding](coding/CONTEXT.md) | hidden unit tests | 3 |
| [debugging](debugging/CONTEXT.md) | hidden unit tests on the fixed code | 3 |
| [math-logic](math-logic/CONTEXT.md) | exact answer | 4 |
| [data-extraction](data-extraction/CONTEXT.md) | field-by-field JSON match | 3 |
| [long-context](long-context/CONTEXT.md) | facts found in a generated 8k-100k token document | 3 |
| [hallucination](hallucination/CONTEXT.md) | says UNKNOWN when it should, answers when it can | 5 |
| [puzzles](puzzles/CONTEXT.md) | simulation: maze walk, ladder steps, sudoku rules | 4 |
| [tool-use](tool-use/CONTEXT.md) | tool-call format, tools used, final answer | 3 |
| [writing](writing/CONTEXT.md) | judge + word count + required elements | 3 |
| [summarization](summarization/CONTEXT.md) | judge + length / format rules | 3 |

## A test file

- Frontmatter: `title`, `difficulty`, `scoring` (list of scorers, each with `method`, `weight` and its fields);
  optional `max_tokens`, `timeout_seconds`, `enabled: false`, `tools` + `lookup_table` (tool-use),
  `generator` (long-context).
- `## Prompt`: sent to the contestant word for word. Must say exactly how to give the answer.
- `## Reference answer`: a perfect answer, never sent. `python _tools/selftest.py` checks it scores full marks.
- `## Judge notes`: judged tests only; key facts for the judge, never sent to contestants.

## Scorer methods (all in `_tools/scorers.py` and `_tools/judge.py`)

| Method | Fields | Scores |
|---|---|---|
| `exact_answer` | `answer` (value or list of accepted values), `tolerance`, `contains` | 1 if `FINAL ANSWER:` matches |
| `contains_all` | `needles` | share of needles in the final answer |
| `abstain` | `answerable`, `answer` | 1 for UNKNOWN on a trick question, or the right answer on a real one |
| `unit_tests` | `tests_file`, `requires` (names to find the right code block) | share of hidden tests passed |
| `json_match` | `expected`, `tolerance`, `sort_lists_by`, `unordered_lists` | share of expected fields correct |
| `maze` | `grid` | 1 shortest, 0.8 longer valid path, 0 otherwise |
| `word_ladder` | `start`, `end`, `allowed` | 1 shortest, 0.7 longer valid ladder |
| `grid_puzzle` | `puzzle`, `box` | 1 for a valid completed grid |
| `tool_use` | `required_tools`, `answer`, `tolerance` | 0.2 format + 0.3 tools used + 0.5 answer |
| `word_count` | `min`, `max` | 1 inside the range, falling to 0 at 50% outside |
| `text_rules` | `must_include`, `must_not_include`, `bullet_count`, `last_line_regex` | share of rules met |
| `judge` | `rubric` (path from the workspace root) | mean of the judge's 0-10 criterion scores |

## Rules for the shelf

- Changing a test changes the competition: archive the current round first (`python _tools/archive_run.py`).
- A test's folder name is its id in every output path; rename only between rounds.
- Run `python _tools/selftest.py` after adding or editing a test.
