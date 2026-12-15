---
title: Invoice to JSON
description: "a pasted supplier invoice with line items"
difficulty: easy
scoring:
  - method: json_match
    weight: 1
    tolerance: 0.01
    expected:
      invoice_number: "INV-2026-0418"
      invoice_date: "2026-03-14"
      due_date: "2026-04-13"
      vendor: "Harbour Lane Office Supply"
      currency: "EUR"
      line_items:
        - {description: "A4 copy paper, 5-ream box", quantity: 4, unit_price: 21.5}
        - {description: "Black gel pens, pack of 12", quantity: 10, unit_price: 6.25}
        - {description: "Desk organiser", quantity: 2, unit_price: 18.9}
      subtotal: 186.3
      vat_rate: 0.21
      total: 225.42
---
# Invoice to JSON

Reading a document laid out for people, not machines.

## Prompt
Extract the data from this invoice into JSON with exactly these keys: `invoice_number`, `invoice_date` and `due_date` (both YYYY-MM-DD), `vendor`, `currency` (3-letter code), `line_items` (a list, in the order shown, of objects with `description`, `quantity`, `unit_price`), `subtotal`, `vat_rate` (as a decimal, e.g. 0.2 for 20%) and `total`. Numbers must be JSON numbers, not strings.

```
HARBOUR LANE OFFICE SUPPLY            Invoice no.: INV-2026-0418
Quay 7, 1011 AB Amsterdam             Date of issue: 14 March 2026
                                      Payment due: 30 days from issue (13/04/2026)
Bill to: Kestrel Design Studio

Qty   Item                                   Unit (€)    Amount (€)
 4    A4 copy paper, 5-ream box                21,50        86,00
10    Black gel pens, pack of 12                6,25        62,50
 2    Desk organiser                           18,90        37,80
                                             -------------------------
                                             Subtotal       186,30
                                             VAT 21%         39,12
                                             TOTAL €        225,42
```

Reply with only the JSON, in one ```json block.

## Reference answer
````text
```json
{
  "invoice_number": "INV-2026-0418",
  "invoice_date": "2026-03-14",
  "due_date": "2026-04-13",
  "vendor": "Harbour Lane Office Supply",
  "currency": "EUR",
  "line_items": [
    {"description": "A4 copy paper, 5-ream box", "quantity": 4, "unit_price": 21.50},
    {"description": "Black gel pens, pack of 12", "quantity": 10, "unit_price": 6.25},
    {"description": "Desk organiser", "quantity": 2, "unit_price": 18.90}
  ],
  "subtotal": 186.30,
  "vat_rate": 0.21,
  "total": 225.42
}
```
````
