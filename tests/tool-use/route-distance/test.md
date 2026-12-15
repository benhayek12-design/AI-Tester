---
title: Mixed-unit route distance
description: "lookup x2, convert, calculator"
difficulty: medium
tools: [lookup, convert, calculator]
lookup_table:
  "route:north": "214 km"
  "route:south": "96 mi"
  "route:east": "131 km"
scoring:
  - method: tool_use
    weight: 1
    required_tools: [lookup, convert]
    answer: 229.0
    tolerance: 0.051
---
# Mixed-unit route distance

The routes are stored in different units: the model must notice and convert before adding.

## Prompt
Our delivery van will drive the north route and then the south route. Route lengths are in the company database (keys look like `route:north`).

What is the total distance in miles, rounded to 1 decimal place?

## Reference answer
{"tool": "lookup", "input": "route:north"}
~~~next~~~
{"tool": "lookup", "input": "route:south"}
~~~next~~~
{"tool": "convert", "input": "214 km to mi"}
~~~next~~~
{"tool": "calculator", "input": "round(132.9734 + 96, 1)"}
~~~next~~~
North is 214 km (132.97 mi), south is 96 mi.

FINAL ANSWER: 229.0
