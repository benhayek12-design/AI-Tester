---
title: Four houses
description: "one solution, checked over all 13,824 arrangements"
difficulty: hard
scoring:
  - method: exact_answer
    weight: 1
    answer: "Dev"
---
# Four houses

A zebra-style puzzle: eight clues, one solution.

## Prompt
Four friends, Ana, Ben, Cleo and Dev, live in a row of four houses numbered 1 to 4 from left to right. Each owns one pet (cat, dog, fish, parrot) and has one favourite drink (tea, coffee, juice, water). No two share a house, pet or drink.

1. Ana lives in house 1.
2. Cleo drinks juice.
3. The cat lives in house 4.
4. Ben owns neither the cat nor the dog.
5. The parrot's owner lives directly to the right of the coffee drinker.
6. Dev lives somewhere to the right of Cleo.
7. The tea drinker lives next to the dog's owner.
8. The fish's owner drinks juice.

Who drinks water? End with a line `FINAL ANSWER: <name>`.

## Reference answer
Houses 1-4: Ana (dog, coffee), Ben (parrot, tea), Cleo (fish, juice), Dev (cat, water).

FINAL ANSWER: Dev
