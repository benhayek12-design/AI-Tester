---
title: Three-bullet postmortem TL;DR
description: "an incident postmortem into exactly 3 bullets"
difficulty: medium
scoring:
  - method: judge
    weight: 0.75
    rubric: stages/03_score/02_judge/references/rubrics/summarization.md
  - method: text_rules
    weight: 0.25
    bullet_count: 3
---
# Three-bullet postmortem TL;DR

Extreme compression of a technical document for executives: what happened, why, what changes.

## Prompt
Write a TL;DR of this incident postmortem for executives: exactly 3 bullet points, each at most 25 words. No heading, no other text.

```
Postmortem: checkout outage, 3 March 2026

Summary
Between 14:02 and 14:49 UTC (47 minutes), about 38% of checkout attempts failed with a timeout. An estimated 9,300 orders were lost or delayed.

Timeline
14:00 A configuration change reduced the cache entry lifetime for product prices from 10 minutes to 10 seconds, intended only for the staging environment.
14:02 The change reached production through a shared configuration file. Cache hit rate fell from 97% to 31%.
14:05 The price database, now receiving three times its usual load, began timing out. Checkout calls the price database synchronously, so checkouts failed.
14:21 On-call engineers were paged; the alert threshold had been set to 20 minutes of errors.
14:44 The configuration change was identified and reverted.
14:49 Cache refilled and error rates returned to normal.

Root cause
Staging and production read the same configuration file, with environment-specific values distinguished only by a naming convention. The deployment pipeline did not validate which environment a change targeted.

What went well
Rollback took under 5 minutes once the cause was found.

Actions
1. Split configuration by environment, with separate files and permissions (owner: Platform team, due 31 March).
2. Add a pipeline check that blocks production changes to cache settings without a second approver (owner: Release engineering, due 17 March).
3. Lower the checkout error alert from 20 minutes to 3 minutes (owner: SRE, done 4 March).
4. Add a fallback so checkout can use the last known price when the price database is slow (owner: Payments team, due 30 April).
```

## Judge notes
Key points: (1) impact: 47-minute outage, ~38% of checkouts failed, ~9,300 orders affected; (2) cause: a staging-only cache setting (10 min to 10 s) reached production via a shared config file, overloading the price database that checkout calls synchronously; slow detection because the alert waited 20 minutes; (3) fixes: separate per-environment config, pipeline approval check, faster alert (done), last-known-price fallback. Numbers must be right.

## Reference answer
- A staging-only cache setting reached production through a shared config file, overloading the price database and breaking checkout.
- For 47 minutes about 38% of checkouts failed, affecting roughly 9,300 orders; a 20-minute alert threshold slowed our response.
- Fixes: separate config per environment, a second approval for production cache changes, a 3-minute alert (done), and a last-known-price fallback.
