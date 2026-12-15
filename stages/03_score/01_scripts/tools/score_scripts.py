"""Stage 03.1: score every answer with the scripts its test lists. Free and exact; no key needed.

One file per answer, mirroring the answer's path: stages/03_score/01_scripts/output/<model>/<category>/<test>.md
Its `status` says what happens next:
  scored       final: no judge part, or no usable answer (scores 0)
  needs_judge  the test also has a judge part: stage 03.2 finishes the score
  excluded     thermal-skipped: left out of every average
Run through `python _tools/run_all.py --stage score.scripts`.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from common import (OUT_SCRIPTS, RETRY_STATUSES, all_specs, answer_files, list_tests, read_frontmatter, read_response,
                    rel, scripts_path, select, sha, write_check, write_frontmatter)
from scorers import SCORERS


def response_sha(meta: dict, text: str) -> str:
    return sha(text + str(meta.get("status")) + str(meta.get("tool_calls", "")))


def weighted(parts: list[dict]) -> float:
    wsum = sum(p["weight"] for p in parts) or 1
    return round(sum(p["weight"] * p["score"] for p in parts) / wsum, 4)


def score_one(test, resp_path, args) -> dict:
    meta, text = read_response(resp_path)
    out_path = scripts_path(meta["model_slug"], test.id)
    resp_sha = response_sha(meta, text)
    old = read_frontmatter(out_path)[0] if out_path.exists() else {}
    if old.get("response_sha") == resp_sha and old.get("status") in ("scored", "needs_judge", "excluded") and not args.rescore:
        return {"path": out_path, "status": "kept"}

    parts, judge_parts = [], []
    status = meta.get("status")
    if status in RETRY_STATUSES:
        final_status, total = "excluded", None
        parts.append({"method": "none", "weight": 1, "score": None,
                      "detail": "left out: the GPU guard cut every attempt off (hardware limit, not the model's fault)"})
    elif status != "ok":
        final_status, total = "scored", 0.0
        parts.append({"method": "none", "weight": 1, "score": 0.0,
                      "detail": f"no usable answer: {status} ({str(meta.get('error', ''))[:200]})"})
    else:
        for spec in test.meta.get("scoring", []):
            method, weight = spec["method"], float(spec.get("weight", 1))
            if method == "judge":
                judge_parts.append({k: v for k, v in spec.items()})
                continue
            params = {k: v for k, v in spec.items() if k not in ("method", "weight")}
            try:
                s, detail = SCORERS[method](test, meta, text, params)
            except Exception as e:  # noqa: BLE001 - a scorer bug must not lose the whole stage
                s, detail = 0.0, f"scorer error: {type(e).__name__}: {e}"
            parts.append({"method": method, "weight": weight, "score": round(float(s), 4), "detail": detail})
        if judge_parts:
            final_status, total = "needs_judge", None
        else:
            final_status, total = "scored", weighted(parts)

    new = {"test": test.id, "category": test.category, "model": meta.get("model"), "model_slug": meta.get("model_slug"),
           "local": meta.get("local"), "status": final_status, "score": total, "parts": parts,
           "judge_parts": judge_parts, "answer": rel(resp_path), "response_sha": resp_sha,
           "scored_at": datetime.now().isoformat(timespec="seconds")}
    write_frontmatter(out_path, new, render(test, meta, new, resp_path, out_path))
    return {"path": out_path, "status": final_status}


def render(test, meta, s, resp_path, out_path) -> str:
    total = {"needs_judge": "script parts only: the judge finishes this score in stage 03.2",
             "excluded": "left out of scores"}.get(s["status"], f"{(s['score'] or 0) * 100:.0f}/100")
    lines = [f"# Script score: {test.id} - {meta.get('model')}", "",
             f"**{total}**  ·  [the answer]({rel(resp_path, out_path.parent)})  ·  [the test]({rel(test.folder / 'test.md', out_path.parent)})",
             "", "| Part | Weight | Score | Detail |", "|---|---|---|---|"]
    for p in s["parts"]:
        sc = "-" if p["score"] is None else f"{p['score'] * 100:.0f}"
        lines.append(f"| {p['method']} | {p['weight']:g} | {sc} | {str(p['detail']).replace('|', '/')[:300]} |")
    for j in s["judge_parts"]:
        lines.append(f"| judge | {float(j.get('weight', 1)):g} | - | scored in stage 03.2 |")
    return "\n".join(lines) + "\n"


def run(args, cfg) -> bool:
    tests = {t.id: t for t in list_tests(args.category.split(",") if args.category else None,
                                        args.tests.split(",") if args.tests else None)}
    wanted_models = {s["slug"] for s in select(all_specs(), args.models)} if args.models else None
    jobs = []
    for p in answer_files():
        model_slug, cat, slug = p.parts[-3], p.parts[-2], p.stem
        if wanted_models and model_slug not in wanted_models:
            continue
        t = tests.get(f"{cat}/{slug}")
        if t:
            jobs.append((t, p))
    if not jobs:
        print("  nothing to score: run stage 02 first")
        return write_check(OUT_SCRIPTS, False, "no answers to score") == "pass"
    print(f"  scoring {len(jobs)} answers by script")
    results = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(score_one, t, p, args): (t, p) for t, p in jobs}
        for f in as_completed(futs):
            t, p = futs[f]
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = {"path": p, "status": f"crashed: {e}"}
            results.append(r)
            if r["status"] != "kept":
                print(f"  {r['status']:<11} {p.parts[-3]:<28} {t.id}")
    crashed = [f"{r['path']}: {r['status']}" for r in results if r["status"].startswith("crashed")]
    if crashed:
        first = write_check(OUT_SCRIPTS, False, f"{len(crashed)} answers could not be scored", crashed[:50])
    else:
        n_judge = sum(1 for t, p in jobs
                      if read_frontmatter(scripts_path(p.parts[-3], t.id))[0].get("status") == "needs_judge")
        first = write_check(OUT_SCRIPTS, True, f"{len(results)} answers scored by script; {n_judge} also need the judge (stage 03.2)")
    print("  check: " + first)
    return first == "pass"
