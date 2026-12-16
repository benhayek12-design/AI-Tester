---
title: 'Payroll: filter, convert, sum'
description: chain six lookups, drop the contractor, convert one salary, then add
difficulty: hard
tools:
- lookup
- calculator
max_turns: 14
lookup_table:
  office:lisbon: 'staff ids: L1, L2, L3, L4'
  staff:L1: Ana Costa, full-time, 3200 EUR per month
  staff:L2: Bruno Reis, contractor, 2900 EUR per month
  staff:L3: Carla Mendes, full-time, 4100 USD per month
  staff:L4: Duarte Lopes, full-time, 2750 EUR per month
  fx:USD-EUR: 1 USD = 0.92 EUR
scoring:
- method: tool_use
  weight: 1
  required_tools:
  - lookup
  - calculator
  answer: 9722.0
  tolerance: 0.5
---
# Payroll: filter, convert, sum

Several lookups, a filter (contractors don't count) and a currency conversion before the sum.

## Prompt
How much does the Lisbon office pay its full-time staff per month in total, in EUR? Contractors do not count.
The company database has keys like `office:lisbon`, `staff:<id>` and `fx:<FROM>-<TO>`.

## Reference answer
{"tool": "lookup", "input": "office:lisbon"}
~~~next~~~
{"tool": "lookup", "input": "staff:L1"}
~~~next~~~
{"tool": "lookup", "input": "staff:L2"}
~~~next~~~
{"tool": "lookup", "input": "staff:L3"}
~~~next~~~
{"tool": "lookup", "input": "staff:L4"}
~~~next~~~
{"tool": "lookup", "input": "fx:USD-EUR"}
~~~next~~~
{"tool": "calculator", "input": "3200 + 4100*0.92 + 2750"}
~~~next~~~
Full-time staff: Ana (3200 EUR), Carla (4100 USD = 3772 EUR), Duarte (2750 EUR). Bruno is a contractor.

FINAL ANSWER: 9722
