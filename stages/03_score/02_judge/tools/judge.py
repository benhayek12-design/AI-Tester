"""The judge: a strong cloud model scores open-ended answers (writing, summaries) against a rubric.

It is blind: it never sees which contestant wrote the answer. It returns one 0-10 score per
rubric criterion, a confidence, and a flag when it thinks a person should look.
"""
from __future__ import annotations

import json
import re

from common import ROOT, SCORE_DIR
from providers import make_provider

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "criteria": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "score": {"type": "integer"},
                    "reason": {"type": "string"},
                },
                "required": ["name", "score", "reason"],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "flag_for_human": {"type": "boolean"},
    },
    "required": ["criteria", "summary", "confidence", "flag_for_human"],
    "additionalProperties": False,
}

MAX_ANSWER_CHARS = 30000
REFERENCES = SCORE_DIR / "02_judge" / "references"   # judge-prompt.md, rubrics/


class Judge:
    def __init__(self, cfg: dict):
        self.spec = dict(cfg.get("judge", {}))
        self.instructions = (REFERENCES / "judge-prompt.md").read_text(encoding="utf-8")
        self.provider = make_provider(self.spec, {"max_tokens": self.spec.get("max_tokens", 16000)})

    @property
    def name(self) -> str:
        return f"{self.spec.get('provider')}:{self.spec.get('model')}"

    def score(self, test, answer: str, params: dict) -> tuple[float, str, dict]:
        rubric_path = ROOT / params.get("rubric", (REFERENCES / "rubrics" / f"{test.category}.md").relative_to(ROOT).as_posix())
        rubric = rubric_path.read_text(encoding="utf-8")
        if len(answer) > MAX_ANSWER_CHARS:
            answer = answer[:MAX_ANSWER_CHARS] + "\n[... answer cut here for judging ...]"
        user = (f"<rubric>\n{rubric}\n</rubric>\n\n"
                f"<task_given_to_the_contestant>\n{test.prompt}\n</task_given_to_the_contestant>\n\n"
                + (f"<notes_for_the_judge>\n{test.judge_notes}\n</notes_for_the_judge>\n\n" if test.judge_notes else "")
                + f"<contestant_answer>\n{answer}\n</contestant_answer>\n\n"
                "Score the contestant's answer now. Return only the JSON object.")
        res = self.provider.chat([{"role": "user", "content": user}], self.instructions,
                                 timeout_s=float(self.spec.get("timeout_seconds", 600)), json_schema=JUDGE_SCHEMA)
        if res.refused:
            raise RuntimeError("judge declined to score this answer")
        data = parse_judge_json(res.text)
        crit = data.get("criteria") or []
        scores = [max(0, min(10, int(c.get("score", 0)))) for c in crit]
        if not scores:
            raise RuntimeError("judge returned no criteria scores")
        value = sum(scores) / len(scores) / 10
        info = {
            "judge": self.name,
            "criteria": {c.get("name", f"c{i}"): max(0, min(10, int(c.get("score", 0)))) for i, c in enumerate(crit)},
            "reasons": {c.get("name", f"c{i}"): c.get("reason", "") for i, c in enumerate(crit)},
            "summary": data.get("summary", ""),
            "confidence": data.get("confidence", "medium"),
            "flag_for_human": bool(data.get("flag_for_human", False)),
        }
        return value, f"judge {value * 10:.1f}/10: {info['summary'][:200]}", info


def parse_judge_json(text: str) -> dict:
    """Structured output gives clean JSON; other judge providers may wrap it in prose or fences."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text or "", re.S)
        if m:
            return json.loads(m.group(0))
        raise RuntimeError(f"judge reply was not JSON: {text[:200]!r}")
