"""Prompt generators for tests whose input is too big to keep in git (long-context haystacks).

A test opts in with frontmatter:
    generator: {type: haystack, words: 24000, seed: 7, needles: [...]}
and puts {{HAYSTACK}} in its prompt. Same seed, same text, every run, every model.
"""
from __future__ import annotations

import random

TOWNS = ["Marrowfield", "Kestrel Bay", "Dunmore", "Ashby Cross", "Larkspur", "Wenlow", "Corran Vale",
         "Hollinsford", "Pellridge", "Saltmarsh End", "Thornbury", "Grieve Hollow", "Easton Mere", "Brackwater"]
TOPICS = ["the harbour council", "the spring market", "the river survey", "the old mill", "the lantern festival",
          "the school board", "the orchard cooperative", "the railway extension", "the town library",
          "the weather station", "the ferry timetable", "the bell foundry", "the glassworks", "the archive project"]
VERBS = ["reported", "announced", "postponed", "reviewed", "approved", "questioned", "celebrated", "documented",
         "measured", "debated", "recorded", "restored"]
DETAILS = ["after a long discussion among residents", "despite unusually heavy rain that week",
           "with support from neighbouring villages", "following a request from local farmers",
           "although several members were absent", "in a meeting that ran well past midnight",
           "according to notes kept by the clerk", "as part of a ten-year plan",
           "while visitors crowded the main square", "under the supervision of a retired engineer"]
NUMBERS = ["three", "seven", "twelve", "forty", "nineteen", "eighty", "two hundred", "sixty-five"]


def _sentence(rng: random.Random) -> str:
    pattern = rng.randrange(4)
    town, topic, verb, detail = rng.choice(TOWNS), rng.choice(TOPICS), rng.choice(VERBS), rng.choice(DETAILS)
    if pattern == 0:
        return f"In {town}, {topic} {verb} its yearly figures {detail}."
    if pattern == 1:
        return f"Records show that {rng.choice(NUMBERS)} people attended {topic} in {town} {detail}."
    if pattern == 2:
        return f"The clerk of {town} noted that {topic} had been {verb} {detail}."
    return f"Visitors to {town} often ask about {topic}, which was {verb} {detail}."


def haystack(test, spec: dict) -> str:
    rng = random.Random(spec.get("seed", 1))
    target = int(spec.get("words", 6000))
    sentences: list[str] = []
    words = 0
    while words < target:
        s = _sentence(rng)
        sentences.append(s)
        words += len(s.split())
    # Place each needle at its requested depth (0.0 = start, 1.0 = end).
    for needle in spec.get("needles", []):
        pos = int(float(needle.get("depth", 0.5)) * len(sentences))
        sentences.insert(pos, needle["text"])
    paragraphs, para = [], []
    for i, s in enumerate(sentences, 1):
        para.append(s)
        if i % 6 == 0:
            paragraphs.append(" ".join(para))
            para = []
    if para:
        paragraphs.append(" ".join(para))
    return test.prompt.replace("{{HAYSTACK}}", "\n\n".join(paragraphs))


GENERATORS = {"haystack": haystack}
