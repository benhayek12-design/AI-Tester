---
title: Budget per person
description: "lookup chain (person -> department -> budget), calculator"
difficulty: medium
tools: [lookup, calculator]
lookup_table:
  "employee:Dana Ortiz": "department=Research; started=2021-04-12"
  "employee:Sam Lee": "department=Sales; started=2019-09-01"
  "department:Research": "annual_budget=480000 USD; headcount=12"
  "department:Sales": "annual_budget=900000 USD; headcount=25"
scoring:
  - method: tool_use
    weight: 1
    required_tools: [lookup, calculator]
    answer: 40000
    tolerance: 0.5
---
# Budget per person

A chain of lookups where each result tells you the next key.

## Prompt
What is the annual budget per person in the department that Dana Ortiz works in? Employee records use keys like `employee:<full name>` and department records use keys like `department:<name>`. Give the final answer as a number in USD.

## Reference answer
{"tool": "lookup", "input": "employee:Dana Ortiz"}
~~~next~~~
{"tool": "lookup", "input": "department:Research"}
~~~next~~~
{"tool": "calculator", "input": "480000 / 12"}
~~~next~~~
Research has a budget of 480,000 USD for 12 people.

FINAL ANSWER: 40000
