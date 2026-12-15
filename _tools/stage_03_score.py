"""Stage 03: score every answer. Scripts first (free, exact), then the judge for open-ended parts.

One score file per answer, mirroring the answer's path:
stages/03_score/output/<model>/<category>/<test>.md
A person's `human_score` (0-10) in a score file is kept and wins over the machine score.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from common import (OUT_RUN, OUT_SCORE, RETRY_STATUSES, list_tests, read_frontmatter, read_response, rel, score_path,
                    sha, write_check, write_frontmatter)
from scorers import SCORERS

KEEP = ("review", "human_score", "human_note")   # fields a person (or stage 04) owns


def load_judge(cfg, args):
    if args.no_judge:
        return None, "judge skipped (--no-judge)"
    try:
        from judge import Judge
        return Judge(cfg), ""
    except Exception as e:  # noqa: BLE001
        return None, f"judge unavailable: {e}"


def score_one(test, resp_path, judge, judge_err, args) -> dict:
    meta, text = read_response(resp_path)
    out_path = score_path(meta["model_slug"], test)
    resp_sha = sha(text + str(meta.get("status")) + str(meta.get("tool_calls", "")))
    old = read_frontmatter(out_path)[0] if out_path.exists() else {}
    same = old.get("response_sha") == resp_sha
    if same and old.get("status") == "scored" and not args.rescore:
        return {"path": out_path, "status": "kept"}

    parts, judge_info, pending = [], None, []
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
            params = {k: v for k, v in spec.items() if k not in ("method", "weight")}
            if method == "judge":
                if judge is None:
                    pending.append("judge")
                    parts.append({"method": "judge", "weight": weight, "score": None, "detail": f"pending: {judge_err}"})
                    continue
                try:
                    s, detail, judge_info = judge.score(test, text, params)
                except Exception as e:  # noqa: BLE001
                    pending.append("judge")
                    parts.append({"method": "judge", "weight": weight, "score": None, "detail": f"pending: judge failed: {e}"})
                    continue
            else:
                try:
                    s, detail = SCORERS[method](test, meta, text, params)
                except Exception as e:  # noqa: BLE001 - a scorer bug must not lose the whole stage
                    s, detail = 0.0, f"scorer error: {type(e).__name__}: {e}"
            parts.append({"method": method, "weight": weight, "score": round(float(s), 4), "detail": detail})
        if pending:
            final_status, total = "pending", None
        else:
            wsum = sum(p["weight"] for p in parts) or 1
            total = round(sum(p["weight"] * p["score"] for p in parts) / wsum, 4)
            final_status = "scored"

    needs_review = bool(judge_info and (judge_info["flag_for_human"] or judge_info["confidence"] == "low"))
    new = {"test": test.id, "category": test.category, "model": meta.get("model"), "model_slug": meta.get("model_slug"),
           "local": meta.get("local"), "status": final_status, "score": total, "parts": parts,
           "response_sha": resp_sha, "scored_at": datetime.now().isoformat(timespec="seconds")}
    if judge_info:
        new["judge"] = judge_info
    new["needs_review"] = needs_review
    for k in KEEP:  # keep a person's review only while the answer it judged is unchanged
        new[k] = old.get(k) if same else None
    if new["human_note"] is None:
        new["human_note"] = ""
    write_frontmatter(out_path, new, render(test, meta, new, resp_path, out_path))
    return {"path": out_path, "status": final_status}


def render(test, meta, s, resp_path, out_path) -> str:
    total = "pending" if s["score"] is None else f"{s['score'] * 100:.0f}/100"
    lines = [f"# Score: {test.id} - {meta.get('model')}", "",
             f"**{total}**  ·  [the answer]({rel(resp_path, out_path.parent)})  ·  [the test]({rel(test.folder / 'test.md', out_path.parent)})",
             "", "| Part | Weight | Score | Detail |", "|---|---|---|---|"]
    for p in s["parts"]:
        sc = "-" if p["score"] is None else f"{p['score'] * 100:.0f}"
        lines.append(f"| {p['method']} | {p['weight']:g} | {sc} | {str(p['detail']).replace('|', '/')[:300]} |")
    j = s.get("judge")
    if j:
        lines += ["", f"## Judge ({j['judge']}, confidence {j['confidence']})", "", j.get("summary", ""), ""]
        for name, val in j["criteria"].items():
            lines.append(f"- **{name}: {val}/10**: {j['reasons'].get(name, '')}")
    lines += ["", "## Human review", "",
              "To override the machine score, set `human_score:` (0-10) in the frontmatter above, and optionally "
              "`human_note:`. Then rebuild the leaderboard: `python _tools/run_all.py --stage leaderboard`.", ""]
    return "\n".join(lines)


def run(args, cfg) -> bool:
    tests = {t.id: t for t in list_tests(args.category.split(",") if args.category else None,
                                        args.tests.split(",") if args.tests else None)}
    files = sorted(p for p in OUT_RUN.glob("*/*/*.md"))
    wanted_models = None
    if args.models:
        from stage_01_contestants import all_specs, select
        wanted_models = {s["slug"] for s in select(all_specs(), args.models)}
    jobs = []
    for p in files:
        model_slug, cat, slug = p.parts[-3], p.parts[-2], p.stem
        if wanted_models and model_slug not in wanted_models:
            continue
        t = tests.get(f"{cat}/{slug}")
        if t:
            jobs.append((t, p))
    if not jobs:
        print("  nothing to score: run stage 02 first")
        return write_check(OUT_SCORE, False, "no answers to score") == "pass"
    judge, judge_err = load_judge(cfg, args)
    jspec = cfg.get("judge", {})
    workers = int(jspec.get("workers", 4))
    if jspec.get("provider") in ("claude_code", "codex"):
        workers = min(workers, 2)  # a subscription has usage limits
    print(f"  scoring {len(jobs)} answers ({'judge: ' + judge.name if judge else judge_err})")
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(score_one, t, p, judge, judge_err, args): (t, p) for t, p in jobs}
        for f in as_completed(futs):
            t, p = futs[f]
            try:
                r = f.result()
            except Exception as e:  # noqa: BLE001
                r = {"path": p, "status": f"crashed: {e}"}
            results.append(r)
            if r["status"] != "kept":
                print(f"  {r['status']:<8} {p.parts[-3]:<28} {t.id}")
    pending = [str(r["path"].relative_to(OUT_SCORE)) for r in results if r["status"] in ("pending",) or r["status"].startswith("crashed")]
    if pending:
        first = write_check(OUT_SCORE, False, f"{len(pending)} answers still need the judge", pending[:50])
    else:
        first = write_check(OUT_SCORE, True, f"{len(results)} answers scored")
    print("  check: " + first)
    return first == "pass"
