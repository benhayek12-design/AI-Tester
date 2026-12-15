---
title: Clean up a contact list
description: "a jumbled contact list with duplicates"
difficulty: medium
scoring:
  - method: json_match
    weight: 1
    sort_lists_by: email
    expected:
      contacts:
        - {name: "Amara Okafor", email: "amara.okafor@northwind.io", phone: "+14155550132"}
        - {name: "Ben Fischer", email: "ben.fischer@lakeview.org", phone: "+16175550199"}
        - {name: "Chloe Martin", email: "chloe@martin-design.co", phone: "+12125550147"}
        - {name: "Diego Alvarez", email: "d.alvarez@sunpeak.com", phone: "+13055550111"}
---
# Clean up a contact list

Normalising formats and merging duplicates: names, emails and phone numbers written five different ways.

## Prompt
Clean up this contact list. Merge duplicate people (same email address, ignoring case) into one entry. For each person give: `name` (First Last, normal capitalisation), `email` (all lowercase), `phone` (E.164 format, e.g. +14155550100; all numbers are in the US). If a duplicate fills in a missing field, use it.

```
OKAFOR, amara   <Amara.Okafor@Northwind.io>   (415) 555-0132
ben fischer - ben.fischer@lakeview.org - phone unknown
Chloe Martin | chloe@martin-design.co | 212.555.0147
diego alvarez, D.Alvarez@SunPeak.com, +1 305 555 0111
Ben Fischer <BEN.FISCHER@LAKEVIEW.ORG> 617-555-0199
amara okafor, amara.okafor@northwind.io, 4155550132
```

Return JSON of the form `{"contacts": [{"name": ..., "email": ..., "phone": ...}, ...]}` in one ```json block, nothing else.

## Reference answer
````text
```json
{"contacts": [
  {"name": "Amara Okafor", "email": "amara.okafor@northwind.io", "phone": "+14155550132"},
  {"name": "Ben Fischer", "email": "ben.fischer@lakeview.org", "phone": "+16175550199"},
  {"name": "Chloe Martin", "email": "chloe@martin-design.co", "phone": "+12125550147"},
  {"name": "Diego Alvarez", "email": "d.alvarez@sunpeak.com", "phone": "+13055550111"}
]}
```
````
