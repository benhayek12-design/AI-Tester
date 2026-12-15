# data-extraction - turn messy text into exact JSON

The contestant reads untidy text and returns JSON in a given shape. The scorer compares every field with the
answer key: score = share of fields right. Numbers allow a small tolerance; phone numbers compare digits only;
text compares case- and space-insensitively.

| Test | Source text |
|---|---|
| [invoice](invoice/test.md) | a pasted supplier invoice with line items |
| [meeting-email](meeting-email/test.md) | an email thread that reschedules a meeting |
| [contacts](contacts/test.md) | a jumbled contact list with duplicates |
