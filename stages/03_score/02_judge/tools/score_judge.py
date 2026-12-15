"""Stage 03.2: the judge model scores the open-ended part of every answer stage 03.1 marked `needs_judge`.

One file per judged answer: stages/03_score/02_judge/output/<model>/<category>/<test>.md, holding the script
parts, the judge's part and the combined score. A person's `human_score` (0-10) here wins over the machine score.
Run through `python _tools/run_all.py --stage score.judge` (`--no-judge` leaves judged parts pending).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from common import (OUT_JUDGE, OUT_SCRIPTS, all_specs, find_answer, judge_path, list_tests, read_frontmatter,
                    read_response, rel, select, write_check, write_frontmatter)

KEEP = ("review", "review_reason", "human_score", "human_note")   # fields a person (or stage 04) owns


def load_judge(cfg, args):
    if args.no_judge:
        return None, "judge skipped (--no-judge)"
    try:
        from judge import Judge
        return Judge(cfg), ""
    except Exception as e:  # noqa: BLE001
        return None, f"judge unavailable: {e}"


def score_one(test, script_file, judge, judge_err, args) -> dict:
    sm, _ = read_frontmatter(script_file)
    out_path = judge_path(sm["model_slug"], test.id)
    old = read_frontmatter(out_path)[0] if out_path.exists() else {}
    same = old.get("response_sha") == sm.get("response_sha")
    if same and old.get("status") == "scored" and not args.rescore:
        return {"path": out_path, "status": "kept"}

    resp_path = find_answer(sm["model_slug"], test.id)
    _, text = read_response(resp_path)
    parts, judge_info, pending = list(sm.get("parts") or []), None, False
    for spec in sm.get("judge_parts") or []:
        weight = float(spec.get("weight", 1))
        params = {k: v for k, v in spec.items() if k not in ("method", "weight")}
        if judge is None:
            pending = True
            parts.append({"method": "judge", "weight": weight, "score": None, "detail": f"pending: {judge_err}"})
            continue
        try:
            s, detail, judge_info = judge.score(test, text, params)
            parts.append({"method": "judge", "weight": weight, "score": round(float(s), 4), "detail": detail})
        except Exception as e:  # noqa: BLE001
            pending = True
            parts.append({"method": "judge", "weight": weight, "score": None, "detail": f"pending: judge failed: {e}"})
    if pending:
        status, total = "pending", None
    else:
        wsum = sum(p["weight"] for p in parts) or 1
        status, total = "scored", round(sum(p["weight"] * p["score"] for p in parts) / wsum, 4)

    new = {"test": test.id, "category": test.category, "model": sm.get("model"), "model_slug": sm.get("model_slug"),
           "local": sm.get("local"), "status": status, "score": total, "parts": parts,
           "answer": rel(resp_path), "script_score": rel(script_file),
           "response_sha": sm.get("response_sha"), "scored_at": datetime.now().isoformat(timespec="seconds")}
    if judge_info:
        new["judge"] = judge_info
    new["needs_review"] = bool(judge_info and (judge_info["flag_for_human"] or judge_info["confidence"] == "low"))
    for k in KEEP:  # keep a person's review only while the answer it judged is unchanged
        new[k] = old.get(k) if same else None
    if new["human_note"] is None:
        new["human_note"] = ""
    write_frontmatter(out_path, new, render(test, new, resp_path, out_path))
    return {"path": out_path, "status": status}


def render(test, s, resp_path, out_path) -> str:
    total = "pending" if s["score"] is None else f"{s['score'] * 100:.0f}/100"
    lines = [f"# Score: {test.id} - {s.get('model')}", "",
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
    wanted_models = {s["slug"] for s in select(all_specs(), args.models)} if args.models else None
    jobs, stale = [], []
    for p in sorted(OUT_SCRIPTS.glob("*/*/*.md")):
        model_slug, cat, slug = p.parts[-3], p.parts[-2], p.stem
        test_id = f"{cat}/{slug}"
        if read_frontmatter(p)[0].get("status") != "needs_judge":
            if judge_path(model_slug, test_id).exists():
                stale.append(judge_path(model_slug, test_id))   # the answer changed and no longer needs the judge
            continue
        if (wanted_models and model_slug not in wanted_models) or test_id not in tests:
            continue
        jobs.append((tests[test_id], p))
    for p in stale:
        p.unlink()
    if not jobs:
        first = write_check(OUT_JUDGE, True, "no answer needs the judge")
        print("  check: " + first)
        return True
    judge, judge_err = load_judge(cfg, args)
    jspec = cfg.get("judge", {})
    workers = int(jspec.get("workers", 4))
    if jspec.get("provider") in ("claude_code", "codex"):
        workers = min(workers, 2)  # a subscription has usage limits
    print(f"  judging {len(jobs)} answers ({'judge: ' + judge.name if judge else judge_err})")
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
    pending = [rel(r["path"], OUT_JUDGE) for r in results if r["status"] == "pending" or r["status"].startswith("crashed")]
    if pending:
        first = write_check(OUT_JUDGE, False, f"{len(pending)} answers still need the judge", pending[:50])
    else:
        first = write_check(OUT_JUDGE, True, f"{len(results)} answers judged")
    print("  check: " + first)
    return first == "pass"
