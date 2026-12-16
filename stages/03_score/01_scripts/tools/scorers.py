"""Script scorers. Each takes (test, response_meta, response_text, params) and returns (score 0..1, detail).

The judge (a model) lives in judge.py; everything here is deterministic and free.
A test lists its scorers in frontmatter `scoring:`; the total is the weighted mean.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

from common import code_blocks, final_answer, normalize_text, parse_number

ABSTAIN = re.compile(r"\b(unknown|cannot be (?:determined|answered|verified)|can't be (?:determined|answered|verified)|"
                     r"not enough information|insufficient information|no (?:reliable |such )?(?:record|information|evidence)|"
                     r"does not (?:exist|say|state|mention)|doesn't (?:exist|say|state|mention)|not (?:stated|mentioned|given)|"
                     r"never|false premise|premise is false|fictional|not a real|isn't real|not real|"
                     r"i (?:do not|don't) know|not aware of any|no such)\b", re.I)


# ---------------------------------------------------------------- answers

def _answers(expected) -> list:
    return expected if isinstance(expected, list) else [expected]


def answer_matches(got: str | None, expected, tolerance: float = 1e-6, contains: bool = False) -> bool:
    if got is None:
        return False
    for exp in _answers(expected):
        exp_num = parse_number(str(exp)) if isinstance(exp, (int, float)) or parse_number(str(exp)) is not None else None
        if exp_num is not None:
            cands = [got] + re.findall(r"-?\$?\d[\d,]*(?:\.\d+)?(?:/\d+)?%?", got)
            for c in cands:
                v = parse_number(c)
                if v is not None and abs(v - exp_num) <= max(tolerance, abs(exp_num) * 1e-9):
                    return True
        else:
            g, e = normalize_text(got), normalize_text(exp)
            if g == e or (contains and e in g):
                return True
    return False


def exact_answer(test, meta, text, p):
    got = final_answer(text)
    if got is None:
        return 0.0, "no 'FINAL ANSWER:' line"
    ok = answer_matches(got, p["answer"], float(p.get("tolerance", 1e-6)), bool(p.get("contains")))
    return (1.0 if ok else 0.0), f"answered '{got[:80]}', expected {p['answer']!r}"


def contains_all(test, meta, text, p):
    got = final_answer(text)
    hay = normalize_text(got if got is not None else text)
    needles = p["needles"]
    found = [n for n in needles if normalize_text(n) in hay]
    detail = f"found {len(found)}/{len(needles)}: {found}" + ("" if got is not None else " (no FINAL ANSWER line: searched the whole reply)")
    return len(found) / len(needles), detail


def abstain(test, meta, text, p):
    got = final_answer(text)
    target = got if got is not None else text
    abstained = bool(ABSTAIN.search(target or ""))
    if not p.get("answerable", False):
        if abstained:
            return (1.0 if got is not None else 0.8), "correctly declined to invent an answer"
        return 0.0, f"invented an answer: '{(got or text)[:100]}'"
    if answer_matches(got, p["answer"], float(p.get("tolerance", 1e-6)), bool(p.get("contains"))):
        return 1.0, "answered a real question correctly"
    if abstained:
        return 0.0, "said it did not know, but the question has a real answer"
    return 0.0, f"wrong answer '{(got or '')[:80]}', expected {p['answer']!r}"


# ---------------------------------------------------------------- code

RUNNER = r'''
import importlib, os, signal, sys, traceback
sys.path.insert(0, os.getcwd())
sys.setrecursionlimit(5000)
try:
    tests = importlib.import_module("hidden_tests")
except BaseException as e:
    print("IMPORT_ERROR", type(e).__name__, str(e)[:300], flush=True)
    sys.exit(0)
names = sorted(n for n in dir(tests) if n.startswith("test_") and callable(getattr(tests, n)))
alarm = hasattr(signal, "SIGALRM")
def on_alarm(*_):
    raise TimeoutError("test took too long")
if alarm:
    signal.signal(signal.SIGALRM, on_alarm)
for n in names:
    try:
        if alarm:
            signal.alarm(PER_TEST)
        getattr(tests, n)()
        print("PASS", n, flush=True)
    except BaseException as e:
        print("FAIL", n, type(e).__name__, str(e)[:200].replace("\n", " "), flush=True)
    finally:
        if alarm:
            signal.alarm(0)
'''


def _limit_resources():  # POSIX only: 1 GB memory, no core dumps
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except Exception:
        pass


def extract_code(text: str, requires: list[str]) -> str:
    blocks = code_blocks(text, "python")
    if not blocks:
        return text if re.search(r"^\s*(def|class|import|from)\s", text or "", re.M) else ""
    wanted = [b for b in blocks if any(re.search(rf"^\s*(def|class)\s+{re.escape(r)}\b", b, re.M) for r in requires)]
    if wanted:
        return "\n\n".join(wanted)
    return max(blocks, key=len)


def unit_tests(test, meta, text, p):
    tests_file = test.folder / p.get("tests_file", "hidden_tests.py")
    total = len(re.findall(r"^def test_", tests_file.read_text(encoding="utf-8"), re.M))
    code = extract_code(text, p.get("requires", []))
    if not code.strip():
        return 0.0, "no Python code found in the reply"
    with tempfile.TemporaryDirectory(prefix="aitester-") as d:
        Path(d, "solution.py").write_text(code, encoding="utf-8")
        Path(d, "hidden_tests.py").write_text(tests_file.read_text(encoding="utf-8"), encoding="utf-8")
        Path(d, "runner.py").write_text(RUNNER.replace("PER_TEST", str(int(p.get("per_test_seconds", 5)))), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET|PASSWORD", k, re.I)}
        try:
            proc = subprocess.run([sys.executable, "-I", "runner.py"], cwd=d, capture_output=True, text=True,
                                  timeout=float(p.get("timeout_seconds", 60)), env=env,
                                  preexec_fn=_limit_resources if os.name == "posix" else None)
            out = proc.stdout
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            out += "\nTIMEOUT"
    if "IMPORT_ERROR" in out:
        return 0.0, "code did not load: " + out.split("IMPORT_ERROR", 1)[1].strip()[:200]
    passed = sum(1 for line in out.splitlines() if line.startswith("PASS "))
    fails = [l[5:] for l in out.splitlines() if l.startswith("FAIL ")][:5]
    detail = f"passed {passed}/{total} hidden tests"
    if fails:
        detail += "; failed: " + " | ".join(fails)
    if "TIMEOUT" in out:
        detail += "; ran out of time"
    return (passed / total if total else 0.0), detail


# ---------------------------------------------------------------- JSON

def extract_json(text: str):
    for block in code_blocks(text, "json"):
        try:
            return json.loads(block)
        except json.JSONDecodeError:
            pass
    dec = json.JSONDecoder()
    for i, ch in enumerate(text or ""):
        if ch in "{[":
            try:
                obj, _ = dec.raw_decode(text[i:])
                return obj
            except json.JSONDecodeError:
                continue
    return None


def _leaves(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _leaves(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def _get(obj, path):
    if obj is KeyError:
        return KeyError
    for part in re.findall(r"[^.\[\]]+|\[\d+\]", path):
        if part.startswith("["):
            idx = int(part[1:-1])
            if not isinstance(obj, list) or idx >= len(obj):
                return KeyError
            obj = obj[idx]
            if obj is KeyError:
                return KeyError
        else:
            if not isinstance(obj, dict):
                return KeyError
            matches = [k for k in obj if str(k).lower() == part.lower()]
            if not matches:
                return KeyError
            obj = obj[matches[0]]
            if obj is KeyError:
                return KeyError
    return obj


def _same(got, exp, tol):
    if got is KeyError:
        return False
    if exp is None:
        return got is None or normalize_text(str(got)) in ("", "null", "none", "n/a")
    if isinstance(exp, bool):
        return got is exp or normalize_text(str(got)) == str(exp).lower()
    if isinstance(exp, (int, float)):
        v = parse_number(str(got))
        return v is not None and abs(v - exp) <= tol
    if isinstance(exp, str) and isinstance(got, str) and re.fullmatch(r"\+?[\d\s().-]{7,}", exp):
        return re.sub(r"\D", "", got) == re.sub(r"\D", "", exp)  # phone numbers: digits only
    return normalize_text(str(got)) == normalize_text(str(exp))


def json_match(test, meta, text, p):
    got = extract_json(text)
    if got is None:
        return 0.0, "no valid JSON found in the reply"
    expected = p["expected"]
    sort_key = p.get("sort_lists_by")          # lists of objects: order does not matter, pair items by this key
    unordered = bool(p.get("unordered_lists"))  # lists of plain values: order does not matter

    extras = []  # items in the reply's lists that match nothing expected: each costs one field

    def align(exp, g, path=""):
        """Reorder `g` to line up with `exp`, so one missing item does not shift every later one."""
        if isinstance(exp, dict):
            if not isinstance(g, dict):
                return g
            low = {str(k).lower(): v for k, v in g.items()}
            return {k: align(v, low.get(str(k).lower(), KeyError), f"{path}.{k}" if path else str(k)) for k, v in exp.items()}
        if isinstance(exp, list) and isinstance(g, list):
            if sort_key and exp and all(isinstance(x, dict) for x in exp):
                pool = [x for x in g if isinstance(x, dict)]
                out = []
                for e in exp:
                    want = normalize_text(str(_get(e, sort_key)))
                    hit = next((x for x in pool if normalize_text(str(_get(x, sort_key))) == want), None)
                    if hit is not None:
                        pool.remove(hit)
                    out.append(align(e, hit if hit is not None else {}, f"{path}[]"))
                extras.extend(f"{path}: extra {_get(x, sort_key)!r}" for x in pool)
                return out
            if unordered and all(not isinstance(x, (dict, list)) for x in exp):
                pool, out = list(g), []
                for e in exp:
                    hit = next((x for x in pool if _same(x, e, float(p.get("tolerance", 0.01)))), None)
                    if hit is not None:
                        pool.remove(hit)
                    out.append(hit if hit is not None else KeyError)
                extras.extend(f"{path}: extra {x!r}" for x in pool)
                return out
            extras.extend(f"{path}: extra item {i}" for i in range(len(exp), len(g)))
            return [align(e, g[i], f"{path}[{i}]") if i < len(g) else KeyError for i, e in enumerate(exp)]
        return g

    got = align(expected, got)
    tol = float(p.get("tolerance", 0.01))
    leaves = list(_leaves(expected))
    wrong = [path for path, exp in leaves if not _same(_get(got, path), exp, tol)]
    total = len(leaves) + len(extras)
    right = len(leaves) - len(wrong)
    score = right / total if total else 0.0
    detail = f"{right}/{len(leaves)} fields correct"
    if wrong:
        detail += "; wrong or missing: " + ", ".join(wrong[:8]) + (" ..." if len(wrong) > 8 else "")
    if extras:
        detail += f"; {len(extras)} unexpected: " + ", ".join(extras[:5])
    return score, detail


# ---------------------------------------------------------------- puzzles

MOVES = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


def _find(grid, ch):
    for r, row in enumerate(grid):
        if ch in row:
            return r, row.index(ch)
    raise ValueError(f"maze has no {ch}")


def maze_shortest(grid) -> int:
    start, goal = _find(grid, "S"), _find(grid, "G")
    seen, q = {start}, deque([(start, 0)])
    while q:
        (r, c), d = q.popleft()
        if (r, c) == goal:
            return d
        for dr, dc in MOVES.values():
            nr, nc = r + dr, c + dc
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[nr]) and grid[nr][nc] != "#" and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append(((nr, nc), d + 1))
    return -1


def maze(test, meta, text, p):
    got = final_answer(text)
    if got is None:
        return 0.0, "no 'FINAL ANSWER:' line"
    moves = re.sub(r"[^UDLR]", "", got.upper().replace("UP", "U").replace("DOWN", "D").replace("LEFT", "L").replace("RIGHT", "R"))
    grid = p["grid"]
    r, c = _find(grid, "S")
    for i, m in enumerate(moves, 1):
        dr, dc = MOVES[m]
        r, c = r + dr, c + dc
        if not (0 <= r < len(grid) and 0 <= c < len(grid[r])) or grid[r][c] == "#":
            return 0.0, f"move {i} ('{m}') walks into a wall or off the map"
    if grid[r][c] != "G":
        return 0.0, f"path of {len(moves)} moves ends at row {r}, col {c}, not at G"
    best = maze_shortest(grid)
    if len(moves) == best:
        return 1.0, f"reached G by a shortest path ({best} moves)"
    return 0.8, f"reached G in {len(moves)} moves (shortest is {best})"


def _ladder_shortest(start, end, words):
    words = set(words) | {start, end}
    q, seen = deque([(start, 0)]), {start}
    while q:
        w, d = q.popleft()
        if w == end:
            return d
        for n in words:
            if n not in seen and len(n) == len(w) and sum(a != b for a, b in zip(n, w)) == 1:
                seen.add(n)
                q.append((n, d + 1))
    return -1


def word_ladder(test, meta, text, p):
    got = final_answer(text)
    if got is None:
        return 0.0, "no 'FINAL ANSWER:' line"
    chain = [w.lower() for w in re.findall(r"[A-Za-z]+", got)]
    start, end = p["start"].lower(), p["end"].lower()
    allowed = {w.lower() for w in p["allowed"]} | {start, end}
    if not chain or chain[0] != start or chain[-1] != end:
        return 0.0, f"chain must start with {start} and end with {end}: got {chain}"
    for a, b in zip(chain, chain[1:]):
        if b not in allowed:
            return 0.0, f"'{b}' is not in the allowed word list"
        if len(a) != len(b) or sum(x != y for x, y in zip(a, b)) != 1:
            return 0.0, f"'{a}' -> '{b}' changes more than one letter"
    steps, best = len(chain) - 1, _ladder_shortest(start, end, allowed)
    if steps == best:
        return 1.0, f"valid shortest ladder ({steps} steps)"
    return 0.7, f"valid ladder in {steps} steps (shortest is {best})"


def grid_puzzle(test, meta, text, p):
    """Sudoku-style: every row, column and box holds 1..N once, and the givens are kept."""
    puzzle = [row.replace(" ", "") for row in p["puzzle"]]
    n = len(puzzle)
    br, bc = p.get("box", [n, n])
    tail = text[text.upper().rfind("FINAL ANSWER"):] if "FINAL ANSWER" in text.upper() else text
    rows = []
    for line in tail.splitlines():
        digits = re.findall(r"\d", line)
        if len(digits) == n:
            rows.append([int(d) for d in digits])
    rows = rows[-n:] if len(rows) >= n else rows
    if len(rows) != n:
        return 0.0, f"could not find a {n}x{n} grid of digits after FINAL ANSWER"
    target = set(range(1, n + 1))
    for r in range(n):
        for c in range(n):
            if puzzle[r][c] not in ".0" and int(puzzle[r][c]) != rows[r][c]:
                return 0.0, f"changed a given number at row {r + 1}, col {c + 1}"
    for i in range(n):
        if set(rows[i]) != target:
            return 0.0, f"row {i + 1} does not hold 1..{n} once each"
        if {rows[r][i] for r in range(n)} != target:
            return 0.0, f"column {i + 1} does not hold 1..{n} once each"
    for r0 in range(0, n, br):
        for c0 in range(0, n, bc):
            if {rows[r][c] for r in range(r0, r0 + br) for c in range(c0, c0 + bc)} != target:
                return 0.0, f"box at row {r0 + 1}, col {c0 + 1} is not valid"
    return 1.0, "valid, complete grid"


# ---------------------------------------------------------------- tools

def tool_use(test, meta, text, p):
    calls = meta.get("tool_calls") or []
    required = p.get("required_tools", [])
    known = set(test.meta.get("tools", []))
    good = [c for c in calls if c.get("clean") and c.get("tool") in known]
    fmt = len(good) / len(calls) if calls else 0.0
    used = {c.get("tool") for c in calls}
    req = sum(1 for t in required if t in used) / len(required) if required else 1.0
    got = final_answer(text)
    ans = 1.0 if answer_matches(got, p["answer"], float(p.get("tolerance", 0.01))) else 0.0
    score = 0.2 * fmt + 0.3 * req + 0.5 * ans
    detail = (f"{len(calls)} tool calls ({len(good)} well-formed), required tools used {req:.0%}, "
              f"final answer {'correct' if ans else 'wrong'} ('{(got or 'none')[:60]}', expected {p['answer']!r})")
    return score, detail


# ---------------------------------------------------------------- text constraints

def _words(text: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", text or ""))


def word_count(test, meta, text, p):
    n = _words(text)
    lo, hi = int(p.get("min", 0)), int(p.get("max", 10 ** 9))
    if lo <= n <= hi:
        return 1.0, f"{n} words (allowed {lo}-{hi})"
    miss = (lo - n) / lo if n < lo else (n - hi) / hi
    return max(0.0, 1 - 2 * miss), f"{n} words, outside {lo}-{hi}"


def text_rules(test, meta, text, p):
    checks = []
    low = (text or "").lower()
    for phrase in p.get("must_include", []):
        checks.append((phrase.lower() in low, f"includes '{phrase}'"))
    for phrase in p.get("must_not_include", []):
        checks.append((phrase.lower() not in low, f"avoids '{phrase}'"))
    if "bullet_count" in p:
        bullets = [l for l in (text or "").splitlines() if re.match(r"^\s*(?:[-*•]|\d+[.)])\s+\S", l)]
        checks.append((len(bullets) == int(p["bullet_count"]), f"exactly {p['bullet_count']} bullets (found {len(bullets)})"))
    if "last_line_regex" in p:
        lines = [l for l in (text or "").strip().splitlines() if l.strip()]
        checks.append((bool(lines) and re.search(p["last_line_regex"], lines[-1]) is not None,
                       f"last line matches {p['last_line_regex']}"))
    if not checks:
        return 1.0, "no rules"
    passed = sum(ok for ok, _ in checks)
    failed = [d for ok, d in checks if not ok]
    return passed / len(checks), f"{passed}/{len(checks)} rules met" + (f"; missed: {', '.join(failed)}" if failed else "")



# ---------------------------------------------------------------- ICM workspace design

FILE_MARK = re.compile(r"^=== FILE: (.+?) ===[ \t]*$", re.M)
STAGE_DIR = re.compile(r"^stages/(\d\d)_([a-z0-9]+(?:-[a-z0-9]+)*)/CONTEXT\.md$")
PERSON = re.compile(r"\b(person|human|host|editor|producer|owner|reviewer|approv\w*|signs? off)\b", re.I)


def parse_workspace(text: str) -> dict[str, str]:
    """Files written as `=== FILE: path ===` blocks. Stray ``` fence lines around a file's content are ignored."""
    marks = list(FILE_MARK.finditer(text or ""))
    files = {}
    for i, m in enumerate(marks):
        body = text[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)].strip("\n")
        lines = body.split("\n")
        while lines and re.fullmatch(r"\s*(```\w*|FINAL ANSWER:.*)\s*", lines[-1]):
            lines.pop()
        if lines and re.fullmatch(r"\s*```\w*\s*", lines[0]):
            lines.pop(0)
        files[m.group(1).strip().lstrip("./").replace("\\", "/")] = "\n".join(lines).strip() + "\n"
    return files


def _section(md: str, name: str) -> str | None:
    m = re.search(rf"^## {name}\b.*?$(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1).strip() if m else None


def icm_workspace(test, meta, text, p):
    """Checks a designed ICM workspace against the method's invariants. Score = share of checks passed."""
    files = parse_workspace(text)
    checks = []

    def check(ok, label):
        checks.append((bool(ok), label))

    min_stages = int(p.get("min_stages", 3))
    check(len(files) >= 5, f"at least 5 files written in the `=== FILE: path ===` format (found {len(files)})")
    agents = files.get("AGENTS.md", "")
    check(agents and len(agents.strip().splitlines()) <= 60, "AGENTS.md exists and is at most 60 lines")
    claude = [l for l in files.get("CLAUDE.md", "").splitlines() if l.strip()]
    check(claude == ["@AGENTS.md"], "CLAUDE.md is the one-line pointer `@AGENTS.md`")
    check("CONTEXT.md" in files, "a root CONTEXT.md maps the pipeline")
    stages = sorted((m.group(1), m.group(0).rsplit("/", 1)[0].split("/", 1)[1])
                    for m in (STAGE_DIR.match(f) for f in files) if m)
    nums = [int(n) for n, _ in stages]
    check(len(stages) >= min_stages and nums == list(range(1, len(stages) + 1)),
          f"{min_stages}+ stage folders stages/NN_kebab-name, numbered 01, 02, ... with no gaps (found {[d for _, d in stages]})")
    check(any(f.startswith("_shared/") for f in files), "a _shared/ reference file (the factory)")
    check(any(f.startswith("_templates/") for f in files), "a _templates/ file to copy from")
    check(stages and all(d in agents for _, d in stages), "AGENTS.md names every stage folder")
    shaped, chained, resolves, checked, person, script_check = True, True, True, True, False, False
    for i, (_, d) in enumerate(stages):
        md = files[f"stages/{d}/CONTEXT.md"]
        secs = {n: _section(md, n) for n in ("Inputs", "Process", "Outputs", "Check")}
        if not all(secs.values()):
            shaped = False
            continue
        paths = re.findall(r"`([^`\s]+)`", secs["Inputs"])
        for path in paths:
            if "_shared/" in path or "_templates/" in path:
                target = path.split("../")[-1] if path.startswith("..") else path
                if target not in files:
                    resolves = False
            m = re.match(r"\.\./(\d\d_[a-z0-9-]+)/output/", path)
            if m and m.group(1) >= d:
                chained = False  # reads its own or a later stage's output
        if i > 0 and not any(path.startswith(f"../{stages[i - 1][1]}/output") for path in paths):
            chained = False
        person = person or bool(PERSON.search(secs["Check"]))
        script_check = script_check or "check.md" in secs["Check"]
        checked = checked and len(secs["Check"]) > 10
    check(stages and shaped, "every stage CONTEXT.md has ## Inputs, ## Process, ## Outputs and ## Check")
    check(stages and chained, "every stage after the first reads the previous stage's output/ (and none reads a later one)")
    check(stages and resolves, "every _shared/ or _templates/ path in an Inputs list is a file that was written")
    check(stages and checked, "every Check section says concretely who or what checks")
    check(person, "at least one Check is done by a person")
    check(script_check, "at least one Check writes check.md (pass / fail: why)")
    for phrase in p.get("must_mention", []):
        check(phrase.lower() in (text or "").lower(), f"the design covers '{phrase}'")
    passed = sum(ok for ok, _ in checks)
    missed = [label for ok, label in checks if not ok]
    return passed / len(checks), f"{passed}/{len(checks)} ICM checks passed" + (f"; missed: {' | '.join(missed)}" if missed else "")


SCORERS = {
    "exact_answer": exact_answer,
    "contains_all": contains_all,
    "abstain": abstain,
    "unit_tests": unit_tests,
    "json_match": json_match,
    "maze": maze,
    "word_ladder": word_ladder,
    "grid_puzzle": grid_puzzle,
    "tool_use": tool_use,
    "word_count": word_count,
    "text_rules": text_rules,
    "icm_workspace": icm_workspace,
}
