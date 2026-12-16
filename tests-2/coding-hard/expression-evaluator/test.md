---
title: Arithmetic expression evaluator
description: 'a parser: precedence, right-associative power, unary minus, errors'
difficulty: hard
scoring:
- method: unit_tests
  weight: 1
  tests_file: hidden_tests.py
  requires:
  - evaluate
---
# Arithmetic expression evaluator

A real parser with the corner cases that trip models up: right-associative powers, where unary minus binds, and rejecting malformed input.

## Prompt
Write a Python function `evaluate(expr: str) -> float` that evaluates an arithmetic expression.
Do not use `eval`, `exec`, `compile`, the `ast` module or any parsing library.

Supported: non-negative integers and decimals (`3`, `0.5`, `12.75`), binary `+ - * /`, `^` for power, unary minus and plus,
parentheses, and any amount of whitespace.

Precedence, highest first:
1. `^`, right-associative: `2^3^2` is 512. Its right operand may carry a sign: `2^-1` is 0.5.
2. Unary minus and plus: `-2^2` is -4, `2*-3` is -6, `--3` is 3.
3. `*` and `/`, left to right.
4. `+` and `-`, left to right.

Division by zero raises `ZeroDivisionError`. Malformed input raises `ValueError`: empty input, a dangling operator,
unbalanced parentheses, two numbers in a row, empty parentheses, unknown characters, or a number like `1.2.3`.
Always return a `float`. It must handle long inputs (20,000 terms) quickly.

Reply with the code in one ```python block.

## Reference answer
```python
def evaluate(expr: str) -> float:
    tokens, i = [], 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(expr) and expr[j].isdigit():
                j += 1
            if j < len(expr) and expr[j] == "." and j + 1 < len(expr) and expr[j + 1].isdigit():
                j += 1
                while j < len(expr) and expr[j].isdigit():
                    j += 1
            tokens.append(("num", float(expr[i:j])))
            i = j
        elif ch in "+-*/^()":
            tokens.append(("op", ch))
            i += 1
        else:
            raise ValueError(f"unexpected character {ch!r}")
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take(val=None):
        nonlocal pos
        tok = peek()
        if tok is None or (val is not None and tok != ("op", val)):
            raise ValueError("malformed expression")
        pos += 1
        return tok

    def parse_expr():
        value = parse_term()
        while peek() in (("op", "+"), ("op", "-")):
            op = take()[1]
            rhs = parse_term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def parse_term():
        value = parse_unary()
        while peek() in (("op", "*"), ("op", "/")):
            op = take()[1]
            rhs = parse_unary()
            if op == "*":
                value *= rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("division by zero")
                value /= rhs
        return value

    def parse_unary():
        if peek() in (("op", "-"), ("op", "+")):
            op = take()[1]
            value = parse_unary()
            return -value if op == "-" else value
        return parse_power()

    def parse_power():
        base = parse_primary()
        if peek() == ("op", "^"):
            take()
            return float(base ** parse_unary())
        return base

    def parse_primary():
        tok = peek()
        if tok is None:
            raise ValueError("unexpected end of expression")
        if tok[0] == "num":
            take()
            return tok[1]
        if tok == ("op", "("):
            take()
            value = parse_expr()
            take(")")
            return value
        raise ValueError(f"unexpected {tok[1]!r}")

    result = parse_expr()
    if pos != len(tokens):
        raise ValueError("unexpected trailing input")
    return float(result)
```
