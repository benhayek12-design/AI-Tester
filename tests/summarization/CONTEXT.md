# summarization - short, faithful, complete

The judge scores against [the summarization rubric](../../_shared/rubrics/summarization.md), using each test's
`## Judge notes` (the key points of the source). Scripts check length and format.

| Test | Source | Output asked for | Judge / script weight |
|---|---|---|---|
| [news-article](news-article/test.md) | local news story, ~520 words | 60-100 word summary | 80 / 20 |
| [meeting-actions](meeting-actions/test.md) | meeting transcript | decisions and owned action items | 80 / 20 |
| [postmortem-tldr](postmortem-tldr/test.md) | incident postmortem | exactly 3 bullets | 75 / 25 |
