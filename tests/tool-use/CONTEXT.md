# tool-use - call tools correctly, then answer from their results

The harness gives the model simulated tools (`calculator`, `lookup`, `convert`, in `_tools/toolsim.py`) through one
plain-text protocol that works for every model: the model replies with one JSON line,
`{"tool": "lookup", "input": "price:SKU-1042"}`, and gets back `TOOL RESULT: ...`. Up to 8 turns.

Score = 20% well-formed calls + 30% used every required tool + 50% correct final answer.
The lookup data lives in each test's `lookup_table`, so the model cannot know it without calling the tool.

| Test | Tools needed |
|---|---|
| [shopping-total](shopping-total/test.md) | lookup x4, calculator |
| [route-distance](route-distance/test.md) | lookup x2, convert, calculator |
| [budget-per-person](budget-per-person/test.md) | lookup chain (person -> department -> budget), calculator |

The `## Reference answer` of a tool test is a script of turns separated by `~~~next~~~` lines, replayed by the
mock contestant in `python _tools/selftest.py`.
