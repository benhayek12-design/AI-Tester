#!/usr/bin/env python3
"""Fetch a fixed sample of real benchmark questions into suite 2, from the official datasets.

    python _tools/fetch_benchmarks.py              8 questions per benchmark (the default sample)
    python _tools/fetch_benchmarks.py --n 20       a bigger sample
    python _tools/fetch_benchmarks.py --only bench-humaneval

Writes tests-2/bench-<name>/<id>/test.md (+ hidden_tests.py for code), in the same shape as every other test,
so the scorers, the selftest and the leaderboard need nothing special. Same --n and --seed: same questions on
every PC. The samples are git-ignored: each dataset has its own licence, and answer keys in a public git history
can leak into future models' training data. Uses the Hugging Face dataset viewer API; needs internet once.

| Folder           | Benchmark                         | Sample                                   | Scored by        |
|------------------|-----------------------------------|------------------------------------------|------------------|
| bench-math500    | MATH-500 (MATH, Hendrycks et al.) | level 5 (hardest), integer answers only  | exact answer     |
| bench-mmlu-pro   | MMLU-Pro (TIGER-Lab)              | any subject, 10 options                  | exact letter     |
| bench-bbh        | BIG-Bench Hard (Suzgun et al.)    | 4 hard tasks, spread evenly              | exact answer     |
| bench-humaneval  | HumanEval (OpenAI)                | any problem                              | its unit tests   |
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yaml  # noqa: E402

from common import SUITES  # noqa: E402

API = "https://datasets-server.huggingface.co"
ROOT2 = SUITES["2"]
BBH_TASKS = ["logical_deduction_seven_objects", "tracking_shuffled_objects_seven_objects",
             "multistep_arithmetic_two", "dyck_languages"]


def get(path: str, **params) -> dict:
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ai-tester-benchmark-fetch"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 - rate limits and hiccups: back off and retry
            if attempt == 4:
                raise SystemExit(f"could not reach the Hugging Face dataset viewer ({e}). Check the internet connection.")
            time.sleep(2 * (attempt + 1))
    return {}


def rows(dataset: str, config: str, offset: int, length: int) -> list[dict]:
    d = get("rows", dataset=dataset, config=config, split="test", offset=offset, length=length)
    return [r["row"] for r in d.get("rows", [])]


def total(dataset: str, config: str) -> int:
    return int(get("rows", dataset=dataset, config=config, split="test", offset=0, length=1)["num_rows_total"])


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:60]


def write(cat: str, name: str, meta: dict, intro: str, prompt: str, reference: str, files: dict | None = None) -> None:
    d = ROOT2 / cat / name
    d.mkdir(parents=True, exist_ok=True)
    front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=1000)
    fence = "````" if "```" in reference else ""
    ref = f"{fence}text\n{reference}\n{fence}" if fence else reference
    (d / "test.md").write_text(f"---\n{front}---\n# {meta['title']}\n\n{intro}\n\n## Prompt\n{prompt.strip()}\n\n"
                               f"## Reference answer\n{ref.strip()}\n", encoding="utf-8", newline="\n")
    for fname, text in (files or {}).items():
        (d / fname).write_text(text, encoding="utf-8", newline="\n")


def source(ds: str, cfg: str, idx, licence: str) -> dict:
    return {"source": f"https://huggingface.co/datasets/{ds}", "config": cfg, "row": idx, "licence": licence}


# ---------------------------------------------------------------- the four benchmarks

def math500(n: int, rng: random.Random) -> int:
    ds, cfg = "HuggingFaceH4/MATH-500", "default"
    pool = []
    for off in range(0, total(ds, cfg), 100):
        for i, r in enumerate(rows(ds, cfg, off, 100)):
            if str(r.get("level")) == "5" and re.fullmatch(r"-?\d+", str(r.get("answer", "")).strip()):
                pool.append((off + i, r))
    for idx, r in rng.sample(pool, min(n, len(pool))):
        write("bench-math500", slug(r["unique_id"].replace(".json", "")),
              {"title": f"MATH-500: {r['subject']} ({slug(r['unique_id'].split('/')[-1].replace('.json', ''))})",
               "description": f"competition maths, level 5, {r['subject']}", "difficulty": "hard", "max_tokens": 32000,
               **source(ds, cfg, idx, "MIT"),
               "scoring": [{"method": "exact_answer", "weight": 1, "answer": int(r["answer"])}]},
              "A real MATH-500 problem from the hardest level, with an integer answer.",
              f"{r['problem']}\n\nThe answer is an integer. End your reply with a line `FINAL ANSWER: <integer>`.",
              f"FINAL ANSWER: {r['answer']}")
    return min(n, len(pool))


def mmlu_pro(n: int, rng: random.Random) -> int:
    ds, cfg = "TIGER-Lab/MMLU-Pro", "default"
    picks = rng.sample(range(total(ds, cfg)), n)
    for idx in picks:
        r = rows(ds, cfg, idx, 1)[0]
        letters = "ABCDEFGHIJ"[:len(r["options"])]
        opts = "\n".join(f"({L}) {o}" for L, o in zip(letters, r["options"]))
        a = r["answer"]
        write("bench-mmlu-pro", f"q{r['question_id']}",
              {"title": f"MMLU-Pro: {r['category']} #{r['question_id']}", "description": f"{len(letters)}-option {r['category']} question",
               "difficulty": "hard", **source(ds, cfg, idx, "MIT"),
               "scoring": [{"method": "exact_answer", "weight": 1, "answer": [a, f"({a})", f"{a})"]}]},
              "A real MMLU-Pro question: up to ten options, so guessing scores about 10%.",
              f"{r['question']}\n\n{opts}\n\nEnd your reply with a line `FINAL ANSWER: <letter>`, the letter only.",
              f"FINAL ANSWER: {a}")
    return len(picks)


def bbh(n: int, rng: random.Random) -> int:
    ds, done = "lukaemon/bbh", 0
    per = [n // len(BBH_TASKS) + (1 if i < n % len(BBH_TASKS) else 0) for i in range(len(BBH_TASKS))]
    for task, k in zip(BBH_TASKS, per):
        for idx in rng.sample(range(total(ds, task)), k):
            r = rows(ds, task, idx, 1)[0]
            target = r["target"].strip()
            mc = bool(re.fullmatch(r"\([A-Z]\)", target))
            answers = [target, target.strip("()")] if mc else list(dict.fromkeys([target, target.replace(" ", "")]))
            how = "the option letter in brackets, e.g. `(A)`" if mc else "the exact answer only"
            write("bench-bbh", f"{slug(task)}-{idx}",
                  {"title": f"BIG-Bench Hard: {task.replace('_', ' ')} #{idx}", "description": task.replace("_", " "),
                   "difficulty": "hard", **source(ds, task, idx, "MIT"),
                   "scoring": [{"method": "exact_answer", "weight": 1, "answer": answers}]},
                  "A real BIG-Bench Hard item, from a task where models long struggled.",
                  f"{r['input']}\n\nThink it through, then end your reply with a line `FINAL ANSWER: <answer>`, giving {how}.",
                  f"FINAL ANSWER: {target}")
            done += 1
    return done


def humaneval(n: int, rng: random.Random) -> int:
    ds, cfg = "openai/openai_humaneval", "openai_humaneval"
    picks = rng.sample(range(total(ds, cfg)), n)
    for idx in picks:
        r = rows(ds, cfg, idx, 1)[0]
        ep = r["entry_point"]
        tests = f"from solution import *  # noqa: F401,F403\n\n{r['test']}\n\n\ndef test_humaneval():\n    check({ep})\n"
        write("bench-humaneval", slug(r["task_id"]),
              {"title": f"HumanEval: {ep} ({r['task_id']})", "description": f"complete the function `{ep}`",
               "difficulty": "hard", **source(ds, cfg, idx, "MIT"),
               "scoring": [{"method": "unit_tests", "weight": 1, "tests_file": "hidden_tests.py", "requires": [ep]}]},
              "A real HumanEval problem, scored by its official unit tests.",
              f"Complete this Python function. Reply with the whole function, including any imports, in one ```python block.\n\n"
              f"```python\n{r['prompt'].rstrip()}\n```",
              f"```python\n{r['prompt']}{r['canonical_solution']}```",
              {"hidden_tests.py": tests})
    return len(picks)


BENCHES = {"bench-math500": math500, "bench-mmlu-pro": mmlu_pro, "bench-bbh": bbh, "bench-humaneval": humaneval}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=8, help="questions per benchmark (default 8)")
    ap.add_argument("--seed", type=int, default=2026, help="sampling seed: same seed, same questions (default 2026)")
    ap.add_argument("--only", help="comma list of benchmark folders, e.g. bench-humaneval")
    a = ap.parse_args()
    wanted = [b for b in BENCHES if not a.only or b in a.only.split(",")]
    for name in wanted:
        folder = ROOT2 / name
        if folder.exists():
            shutil.rmtree(folder)  # a refresh replaces the old sample entirely; it is generated, git-ignored data
        got = BENCHES[name](a.n, random.Random(f"{a.seed}:{name}"))
        print(f"{name}: {got} questions -> {folder.relative_to(ROOT2.parent).as_posix()}/")
    print("Done. Run `python _tools/selftest.py` to check every answer key scores full marks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
