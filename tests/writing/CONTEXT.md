# writing - open-ended writing, scored by the judge plus hard rules

The judge (`_shared/judge-prompt.md`) scores each answer against [the writing rubric](../../_shared/rubrics/writing.md).
Scripts check what can be checked exactly: word count and required elements. These are the tests worth a
human spot-check (stage 04).

| Test | Form | Judge / script weight |
|---|---|---|
| [lighthouse-story](lighthouse-story/test.md) | short fiction, 300-400 words, fixed elements | 70 / 30 |
| [four-day-week-oped](four-day-week-oped/test.md) | persuasive op-ed for a sceptical reader, 250-350 words | 80 / 20 |
| [product-description](product-description/test.md) | marketing copy, 100-150 words, banned word | 70 / 30 |
