# Competition rules - what keeps the contest fair

1. **Same questions, same instructions.** Every contestant gets the same test prompt and the same system prompt ([contestant-system-prompt.md](../stages/02_run/references/contestant-system-prompt.md)). Nothing is tuned per model.
2. **No peeking.** The `## Reference answer` and `## Judge notes` sections of a test are never sent to contestants. Coding tests keep their checks in `hidden_tests.py`, which only the scorer reads.
3. **One attempt.** Each test is asked once. A network or API error is retried (it is not the model's fault); a wrong answer is not.
4. **Scored by scripts first.** Anything with a right answer (code, maths, JSON, puzzles, tool use, long context, honesty) is scored by a script, the same way for everyone. Only open-ended work (writing, summaries) goes to the judge.
5. **The judge is blind** to which model wrote an answer. If the judge model is also a contestant, note it next to the results: a judge can favour its own style.
6. **Errors, timeouts and refusals score 0.** A test the GPU guard had to cut off three times is left out of that model's average (a hardware limit, not the model's fault) and shown as a thermal skip.
7. **Humans have the last word.** A `human_score` in a judge score file (stage 03.2) replaces the machine score.
8. **Model code runs on your machine.** Coding answers run in a temporary folder with a time limit, 1 GB of memory (Linux/macOS) and no API keys in the environment. That is basic isolation, not a sandbox: if that worries you, run the scoring stage inside a VM or container.
9. **Change tests between rounds, not during one.** Archive a finished round (`python _tools/archive_run.py "name"`) before changing tests, prompts or rubrics.
