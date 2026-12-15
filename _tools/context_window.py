"""Automatic context window for local models.

Ollama and LM Studio only read as many tokens as their context window holds; anything beyond is
cut off silently. So before each local test the run estimates how big the window must be
(prompt + system prompt + room for the answer), rounds it up to a standard size, and caps it at
what the model supports and at your own limit (`max_context`, for VRAM).

Settings: `auto_context:` in _shared/competition.yaml; per model `context: auto | <number>` and
`max_context: <number>` in _shared/models.yaml.
"""
from __future__ import annotations

STEPS = [4096, 8192, 16384, 32768, 49152, 65536, 98304, 131072, 196608, 262144]


def estimate_tokens(text: str, chars_per_token: float = 3.5) -> int:
    """Deliberately generous: real tokenizers give about 4 characters per token for English."""
    return int(len(text or "") / chars_per_token) + 1


def needed(prompt: str, system: str, max_tokens: int, cfg: dict, tool_test: bool = False) -> int:
    ac = cfg.get("auto_context") or {}
    cpt = float(ac.get("chars_per_token", 3.5))
    reserve = min(int(max_tokens), int(ac.get("answer_reserve", 8192)))
    n = estimate_tokens(prompt, cpt) + estimate_tokens(system, cpt) + reserve + 256
    if tool_test:
        n += int(ac.get("tool_turn_reserve", 4096))  # tool calls and results pile up over the turns
    return n


def choose(need: int, model_max: int | None, cap: int | None, minimum: int = 4096) -> tuple[int, str]:
    """Return (window, warning). The window is the smallest standard step that fits `need`."""
    limit = min(x for x in (model_max, cap) if x) if (model_max or cap) else None
    size = next((s for s in STEPS if s >= max(need, minimum)), need)
    if limit and size > limit:
        size = limit
    warning = ""
    if size < need:
        who = "the model's maximum" if model_max and size == model_max else "your max_context limit"
        warning = (f"this test may need up to {need} tokens (a generous estimate) but {who} is {size}: "
                   "if the prompt does not fit, its start is cut off")
    return size, warning
