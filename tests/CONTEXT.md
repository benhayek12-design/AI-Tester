# tests - the question bank, one folder per test

Every test is `tests/<category>/<test-name>/test.md`, plus any file its scorer needs (`hidden_tests.py` for code).
Stage 02 sends each test's `## Prompt` to every contestant; stage 03 scores the answer with the scorers listed in
its frontmatter: scripts in 03.1, the judge in 03.2. Every test, with what it checks and how it is scored:
[_index.md](_index.md), generated from the tests themselves.

## Categories

| Category | How an answer is scored |
|---|---|
| coding | The code is pulled out of the reply and run against the test's `hidden_tests.py` in a temporary folder; score = share of hidden tests passed. Contestants never see the hidden tests. |
| debugging | The contestant gets broken code and its intended behaviour (the docstrings are the spec) and returns the fixed code, scored by `hidden_tests.py` like coding. |
| math-logic | The reply ends with `FINAL ANSWER: ...`, compared with the answer key (numbers within a tolerance, fractions and percentages understood). Every key was checked by brute force. |
| data-extraction | The reply is JSON in a given shape; score = share of fields matching the key. Numbers allow a small tolerance, phone numbers compare digits only, text ignores case and spacing. |
| long-context | The prompt is built at run time by [long-context/generators.py](long-context/generators.py): town records from a fixed seed, with "needles" at set depths. Score = share of needle facts in the final answer. The 100k test costs about 100k input tokens per cloud model. |
| hallucination | Trick questions (an invented person, a false premise, a fact not in the given text) need `FINAL ANSWER: UNKNOWN`; control questions need the real answer, so always saying UNKNOWN scores badly too. |
| puzzles | A script replays the answer: walks the maze, checks every ladder step, validates the sudoku grid. Any correct solution scores; a valid but longer route scores a little less. |
| tool-use | Simulated tools (`calculator`, `lookup`, `convert`, in [toolsim.py](../stages/02_run/tools/toolsim.py)) through one plain-text protocol: the model replies with one JSON line such as `{"tool": "lookup", "input": "price:SKU-1042"}` and gets `TOOL RESULT: ...` back, up to 8 turns. Score = 20% well-formed calls + 30% every required tool used + 50% correct final answer. The data lives in each test's `lookup_table`. |
| writing | The judge scores against [the writing rubric](../stages/03_score/02_judge/references/rubrics/writing.md); scripts check word count and required elements. The tests most worth a human spot-check. |
| summarization | The judge scores against [the summarization rubric](../stages/03_score/02_judge/references/rubrics/summarization.md), using the test's `## Judge notes`; scripts check length and format. |

## Add or edit a test
1. Copy [_template.md](_template.md) to `tests/<category>/<test-name>/test.md` and fill it in. For coding, also write
   `hidden_tests.py` with `def test_...()` functions that import from `solution`.
2. Run `python _tools/test_index.py` to rebuild `_index.md`.
3. Run `python _tools/selftest.py`: it fails if the index is stale or the reference answer does not score full marks.

## A test file
- Frontmatter: `title`, `description` (one line, shown in the index), `difficulty`, `scoring` (a list of scorers,
  each with `method`, `weight` and its fields); optional `max_tokens`, `timeout_seconds`, `enabled: false`,
  `tools` + `lookup_table` (tool-use), `generator` (long-context).
- `## Prompt`: sent to the contestant word for word. It must say exactly how to give the answer.
- `## Reference answer`: a perfect answer, never sent. For a tool-use test it is a script of turns separated by
  `~~~next~~~` lines, replayed by the selftest's mock contestant.
- `## Judge notes`: judged tests only; the key facts for the judge, never sent to contestants.

## Scorer methods
Script methods are in [scorers.py](../stages/03_score/01_scripts/tools/scorers.py); `judge` is in [judge.py](../stages/03_score/02_judge/tools/judge.py).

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
| `icm_workspace` | `min_stages`, `must_mention` | share of ICM checks passed by a workspace written as `=== FILE: path ===` blocks: map, pointer, numbered stages, four-section contracts, chained outputs, resolving paths, checks |
| `judge` | `rubric` (path from the workspace root; default `stages/03_score/02_judge/references/rubrics/<category>.md`) | mean of the judge's 0-10 criterion scores |

## Rules
- Changing a test changes the competition: archive the current round first (`python _tools/archive_run.py "name"`).
- A test's folder name is its id in every output path; rename it only between rounds.
