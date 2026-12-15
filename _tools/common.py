"""Shared helpers: paths, config, frontmatter files, tests, answer extraction.

Every other script in _tools/ imports this. Standard library + PyYAML only.
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is missing. Run: pip install -r requirements.txt")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# The workspace root is the folder that holds _tools/. AITESTER_ROOT overrides it (used by selftest).
ROOT = Path(os.environ.get("AITESTER_ROOT") or Path(__file__).resolve().parent.parent)
SHARED = ROOT / "_shared"
TESTS = ROOT / "tests"
STAGES = ROOT / "stages"
OUT_CONTESTANTS = STAGES / "01_contestants" / "output"
OUT_RUN = STAGES / "02_run" / "output"
OUT_SCORE = STAGES / "03_score" / "output"
OUT_REVIEW = STAGES / "04_review" / "output"
OUT_LEADERBOARD = STAGES / "05_leaderboard" / "output"

# Statuses a response file can carry.
FINAL_STATUSES = {"ok", "error", "timeout", "refused"}   # a result; scored (non-ok scores 0)
RETRY_STATUSES = {"thermal-skipped"}                       # not a result; retried on the next run


# ---------------------------------------------------------------- config

def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config() -> dict:
    """competition.yaml, models.yaml and safety.yaml merged into one dict."""
    cfg = load_yaml(SHARED / "competition.yaml")
    cfg["models"] = load_yaml(SHARED / "models.yaml")
    cfg["safety"] = load_yaml(SHARED / "safety.yaml")
    return cfg


def load_dotenv(path: Path | None = None) -> None:
    """Read KEY=VALUE lines from .env into os.environ (existing variables win)."""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s or "model"


# ---------------------------------------------------------------- frontmatter files

def read_frontmatter(path: Path) -> tuple[dict, str]:
    text = Path(path).read_text(encoding="utf-8")
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            meta = yaml.safe_load(text[4:end]) or {}
            return meta, text[end + 5:]
    return {}, text


def write_frontmatter(path: Path, meta: dict, body: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=1000)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(f"---\n{front}---\n{body}", encoding="utf-8")
    tmp.replace(path)  # atomic: a crash never leaves half a file


def write_check(folder: Path, ok: bool, why: str = "", details: list[str] | None = None) -> str:
    """Write check.md: first line `pass` or `fail: <why>` (the ICM check convention)."""
    first = "pass" if ok else f"fail: {why}"
    lines = [first, ""]
    if ok and why:
        lines += [why, ""]
    for d in details or []:
        lines.append(f"- {d}")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "check.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return first


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def rel(path: Path, start: Path | None = None) -> str:
    """Relative POSIX path, for links inside generated markdown."""
    return Path(os.path.relpath(path, start or ROOT)).as_posix()


# ---------------------------------------------------------------- tests

SECTION = re.compile(r"^## (Prompt|Reference answer|Judge notes|Notes)\s*$", re.M)


@dataclass
class Test:
    id: str                 # "coding/roman-numerals"
    category: str
    slug: str
    folder: Path
    meta: dict
    prompt: str
    reference: str = ""     # never sent to contestants
    judge_notes: str = ""   # given to the judge only
    extras: dict = field(default_factory=dict)

    @property
    def title(self) -> str:
        return self.meta.get("title", self.slug)


def load_test(test_md: Path) -> Test:
    meta, body = read_frontmatter(test_md)
    parts = SECTION.split(body)
    sections = {parts[i]: parts[i + 1].strip("\n") for i in range(1, len(parts) - 1, 2)}
    folder = test_md.parent
    category = folder.parent.name
    t = Test(
        id=f"{category}/{folder.name}",
        category=category,
        slug=folder.name,
        folder=folder,
        meta=meta,
        prompt=sections.get("Prompt", "").strip(),
        reference=strip_fence_wrapper(sections.get("Reference answer", "")),
        judge_notes=sections.get("Judge notes", "").strip(),
    )
    if not t.prompt:
        raise ValueError(f"{test_md}: no '## Prompt' section")
    gen = meta.get("generator")
    if gen:
        from generators import GENERATORS  # local import: only long-context tests need it
        t.prompt = GENERATORS[gen["type"]](t, gen)
    return t


def strip_fence_wrapper(text: str) -> str:
    """A reference answer may be wrapped in ````text fences to keep markdown out of it."""
    text = text.strip("\n")
    m = re.match(r"^````\w*\n(.*)\n````\s*$", text, re.S)
    return m.group(1) if m else text


def list_tests(categories: list[str] | None = None, only: list[str] | None = None) -> list[Test]:
    tests = []
    for test_md in sorted(TESTS.glob("*/*/test.md")):
        cat = test_md.parent.parent.name
        tid = f"{cat}/{test_md.parent.name}"
        if categories and cat not in categories:
            continue
        if only and not any(tid == o or tid.startswith(o.rstrip("/") + "/") or test_md.parent.name == o for o in only):
            continue
        meta, _ = read_frontmatter(test_md)
        if meta.get("enabled", True) is False:
            continue
        tests.append(load_test(test_md))
    return tests


def response_path(model_slug: str, test: Test) -> Path:
    return OUT_RUN / model_slug / test.category / f"{test.slug}.md"


def score_path(model_slug: str, test: Test) -> Path:
    return OUT_SCORE / model_slug / test.category / f"{test.slug}.md"


def read_response(path: Path) -> tuple[dict, str]:
    """Return (frontmatter, raw model text). The body starts with one '# ' title line."""
    meta, body = read_frontmatter(path)
    if body.startswith("# "):
        body = body.split("\n", 1)[1] if "\n" in body else ""
        body = body[1:] if body.startswith("\n") else body
    return meta, body


# ---------------------------------------------------------------- answer extraction

FINAL = re.compile(r"FINAL ANSWER\s*[:：]\s*(.*)", re.I)


def final_answer(text: str) -> str | None:
    """The text after the last 'FINAL ANSWER:' (rest of that line, or the next line if empty)."""
    matches = list(FINAL.finditer(text or ""))
    if not matches:
        return None
    m = matches[-1]
    ans = m.group(1).strip()
    if not ans:
        rest = text[m.end():].strip().splitlines()
        ans = rest[0].strip() if rest else ""
    return clean_answer(ans)


def clean_answer(ans: str) -> str:
    ans = ans.strip()
    ans = re.sub(r"^[*_`\s]+|[*_`\s]+$", "", ans)       # markdown emphasis / code ticks
    ans = re.sub(r"^\\boxed\{(.*)\}$", r"\1", ans)
    ans = ans.rstrip(".").strip()
    return ans


def code_blocks(text: str, lang: str | None = None) -> list[str]:
    blocks = re.findall(r"```([\w+-]*)[^\n]*\n(.*?)```", text or "", re.S)
    if lang:
        tagged = [b for l, b in blocks if l.lower() in (lang, lang[:2])]
        if tagged:
            return tagged
    return [b for _, b in blocks]


def parse_number(s: str) -> float | None:
    """'1,234.50' -> 1234.5, '$12' -> 12, '5/18' -> 0.2777.., '27.8%' -> 0.278."""
    if s is None:
        return None
    t = str(s).strip().lower()
    t = re.sub(r"[,$€£¥\s]|usd|eur|dollars?|euros?", "", t)
    try:
        if re.fullmatch(r"-?\d+(\.\d+)?/-?\d+(\.\d+)?", t):
            a, b = t.split("/")
            return float(a) / float(b)
        if t.endswith("%"):
            return float(t[:-1]) / 100
        return float(t)
    except (ValueError, ZeroDivisionError):
        return None


def normalize_text(s: str) -> str:
    s = str(s).casefold().strip()
    s = re.sub(r"[\"'`*_]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.rstrip(".").strip()
