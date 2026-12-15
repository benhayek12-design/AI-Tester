---
title: Basket total with tax
description: "lookup x4, calculator"
difficulty: easy
tools: [lookup, calculator]
lookup_table:
  "price:SKU-1042": "12.99 USD"
  "price:SKU-2210": "4.50 USD"
  "price:SKU-3307": "23.75 USD"
  "tax_rate:CA": "7.25%"
  "tax_rate:OR": "0%"
scoring:
  - method: tool_use
    weight: 1
    required_tools: [lookup, calculator]
    answer: 76.92
    tolerance: 0.011
---
# Basket total with tax

Several lookups, then one calculation. Guessing prices is impossible: they exist only in the tool.

## Prompt
A customer in region CA buys 3 units of SKU-1042, 2 units of SKU-2210 and 1 unit of SKU-3307. Prices and tax rates are in the company database (keys look like `price:SKU-1042` and `tax_rate:CA`).

What does the customer pay in total, including sales tax, rounded to 2 decimals? Give the final answer as a number in USD.

## Reference answer
{"tool": "lookup", "input": "price:SKU-1042"}
~~~next~~~
{"tool": "lookup", "input": "price:SKU-2210"}
~~~next~~~
{"tool": "lookup", "input": "price:SKU-3307"}
~~~next~~~
{"tool": "lookup", "input": "tax_rate:CA"}
~~~next~~~
{"tool": "calculator", "input": "round((3*12.99 + 2*4.50 + 23.75) * 1.0725, 2)"}
~~~next~~~
Subtotal 71.72, tax 7.25%.

FINAL ANSWER: 76.92
