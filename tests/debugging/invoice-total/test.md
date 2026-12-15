---
title: Fix the invoice code
description: "planted bugs: mutable default argument, wrong discount maths, unreachable branch"
difficulty: medium
scoring:
  - method: unit_tests
    weight: 1
    tests_file: hidden_tests.py
    requires: [add_item, invoice_total, bulk_discount]
---
# Fix the invoice code

Three planted bugs across three functions: a shared mutable default, wrong discount maths, and a branch that can never run.

## Prompt
This small invoicing module has bugs. The docstrings describe the correct behaviour. Find and fix every bug, keeping the function names and signatures.

```python
def add_item(item, cart=[]):
    """Append item to cart and return the cart. With no cart given, start a new empty one."""
    cart.append(item)
    return cart


def invoice_total(items, discount_percent=0, tax_rate=0.08):
    """items: list of (name, unit_price, quantity).
    The discount is a percentage taken off the subtotal, before tax.
    Returns the total rounded to 2 decimals."""
    subtotal = 0
    for name, price, qty in items:
        subtotal += price * qty
    discounted = subtotal - discount_percent
    total = discounted + discounted * tax_rate
    return round(total, 2)


def bulk_discount(qty):
    """Discount percent for a quantity: 20 for 50 or more units, 10 for 10 or more, otherwise 0."""
    if qty > 10:
        return 10
    elif qty >= 50:
        return 20
    return 0
```

Reply with a one-line note per bug, then the complete fixed module in one ```python block.

## Reference answer
````text
- `cart=[]` is shared between calls; default to `None` and make a new list.
- The discount is a percentage: multiply by `(1 - discount_percent / 100)` instead of subtracting.
- `bulk_discount` tests `> 10` first, so 10 units get nothing and the 50+ branch never runs.

```python
def add_item(item, cart=None):
    """Append item to cart and return the cart. With no cart given, start a new empty one."""
    if cart is None:
        cart = []
    cart.append(item)
    return cart


def invoice_total(items, discount_percent=0, tax_rate=0.08):
    """items: list of (name, unit_price, quantity).
    The discount is a percentage taken off the subtotal, before tax.
    Returns the total rounded to 2 decimals."""
    subtotal = 0
    for name, price, qty in items:
        subtotal += price * qty
    discounted = subtotal * (1 - discount_percent / 100)
    total = discounted + discounted * tax_rate
    return round(total, 2)


def bulk_discount(qty):
    """Discount percent for a quantity: 20 for 50 or more units, 10 for 10 or more, otherwise 0."""
    if qty >= 50:
        return 20
    elif qty >= 10:
        return 10
    return 0
```
````
