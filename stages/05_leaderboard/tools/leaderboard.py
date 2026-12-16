"""Stage 05: rank the contestants. Writes leaderboard.md, leaderboard.csv, results-by-test.md, then report.html.

Run through `python _tools/run_all.py --stage leaderboard`.
"""
from __future__ import annotations

import csv
import statistics
from datetime import datetime

from common import OUT_LEADERBOARD, current_suite, OUT_SCRIPTS, answer_files, final_score_file, list_tests, read_frontmatter, write_check


def final_score(meta: dict):
    if meta.get("human_score") is not None:
        return max(0.0, min(10.0, float(meta["human_score"]))) / 10
    return meta.get("score")


def fmt(v, scale=100, digits=0):
    return "-" if v is None else f"{v * scale:.{digits}f}"


def gather(cfg) -> dict:
    """Every number the leaderboard and the report show, computed once."""
    tests = list_tests()
    cats = sorted({t.category for t in tests})
    weights = {c: float((cfg.get("category_weights") or {}).get(c, 1)) for c in cats}
    models: dict = {}
    for p in sorted(OUT_SCRIPTS.glob("*/*/*.md")):   # one script score per answer; judged ones point on to 03.2
        meta, _ = read_frontmatter(p)
        slug = meta.get("model_slug")
        if not slug:
            continue
        m = models.setdefault(slug, {"name": meta.get("model"), "local": meta.get("local"), "scores": {}, "meta": {}})
        m["scores"][meta["test"]] = final_score_file(slug, meta["test"])[0]
    for slug, m in models.items():
        for p in answer_files(slug):
            rm, _ = read_frontmatter(p)
            m["meta"][rm.get("test")] = rm

    rows = []
    for slug, m in models.items():
        per_cat, gaps = {}, []
        for c in cats:
            vals = []
            for t in (t for t in tests if t.category == c):
                s = m["scores"].get(t.id)
                v = final_score(s) if s and s.get("status") == "scored" else None
                if v is None:
                    gaps.append(t.id)
                else:
                    vals.append(v)
            per_cat[c] = sum(vals) / len(vals) if vals else None
        have = [c for c in cats if per_cat[c] is not None]
        overall = (sum(per_cat[c] * weights[c] for c in have) / sum(weights[c] for c in have)) if have else None
        rm = list(m["meta"].values())
        tps = [r["tokens_per_s"] for r in rm if r.get("tokens_per_s")]
        ttft = [r["ttft_s"] for r in rm if r.get("ttft_s") is not None]
        secs = [r["seconds"] for r in rm if r.get("seconds") is not None]
        statuses = [r.get("status") for r in rm]
        reviewed = [s for s in m["scores"].values() if s.get("human_score") is not None and s.get("score") is not None]
        rows.append({
            "slug": slug, "name": m["name"], "where": "local" if m["local"] else "cloud", "overall": overall,
            "per_cat": per_cat, "gaps": gaps,
            "tok_s": statistics.median(tps) if tps else None, "ttft": statistics.median(ttft) if ttft else None,
            "avg_s": sum(secs) / len(secs) if secs else None, "out_tokens": sum(r.get("output_tokens") or 0 for r in rm),
            "errors": sum(s in ("error", "timeout") for s in statuses), "refused": statuses.count("refused"),
            "thermal": statuses.count("thermal-skipped"),
            "ran_code": sum(1 for r in rm if r.get("commands_run")),
            "gpu_peak": max((r["gpu_peak_c"] for r in rm if r.get("gpu_peak_c") is not None), default=None),
            "reviewed": len(reviewed),
            "judge_gap": (sum(abs(s["human_score"] / 10 - s["score"]) for s in reviewed) / len(reviewed)) if reviewed else None,
        })
    rows.sort(key=lambda r: -1 if r["overall"] is None else r["overall"], reverse=True)

    return {"tests": tests, "cats": cats, "weights": weights, "models": models, "rows": rows}


def run(args, cfg) -> bool:
    g = gather(cfg)
    tests, cats, weights, models, rows = g["tests"], g["cats"], g["weights"], g["models"], g["rows"]
    short = {c: c.replace("-", " ").title() for c in cats}
    md = ["# Leaderboard", "",
          f"Test suite {current_suite()}. Generated {datetime.now():%Y-%m-%d %H:%M} by `python _tools/run_all.py --stage leaderboard`. Do not edit by hand.",
          "Scores are 0-100. Overall = the mean of the category scores"
          + (" (weighted, see `_shared/competition.yaml`)." if len(set(weights.values())) > 1 else ", each category counting the same."),
          "A person's `human_score` replaces the machine score wherever one was given.", "",
          "## Overall", "",
          "| # | Contestant | Where | Overall | " + " | ".join(short[c] for c in cats) + " |",
          "|---|---|---|---|" + "---|" * len(cats)]
    for i, r in enumerate(rows, 1):
        flag = " *" if r["gaps"] else ""
        md.append(f"| {i} | {r['name']}{flag} | {r['where']} | **{fmt(r['overall'], 100, 1)}** | "
                  + " | ".join(fmt(r["per_cat"][c]) for c in cats) + " |")
    if any(r["gaps"] for r in rows):
        md += ["", "\\* incomplete: some tests have no final score yet (missing, pending judge, or thermal-skipped). "
               "See `../../03_score/02_judge/output/check.md`."]
    md += ["", "## Speed and reliability", "",
           "| Contestant | Where | Tokens/s (median) | First token (median s) | Avg s per test | Output tokens | Errors/timeouts | Refusals | Thermal skips | Ran code | GPU peak °C |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -(r["tok_s"] or 0)):
        md.append(f"| {r['name']} | {r['where']} | {fmt(r['tok_s'], 1, 1)} | {fmt(r['ttft'], 1, 2)} | {fmt(r['avg_s'], 1, 1)} | "
                  f"{r['out_tokens']} | {r['errors']} | {r['refused']} | {r['thermal']} | {r['ran_code']} | {fmt(r['gpu_peak'], 1, 0)} |")
    md += ["", "*Ran code*: answers where the model ran a command while answering. Only the ChatGPT-subscription "
           "route (Codex) can do this; every other contestant answers without tools.", "", "## Human review", "",
           "| Contestant | Answers you reviewed | Avg gap between you and the judge (0-100) |", "|---|---|---|"]
    for r in rows:
        md.append(f"| {r['name']} | {r['reviewed']} | {fmt(r['judge_gap'], 100, 1)} |")
    md += ["", "A large gap means the judge and you disagree: read `../../03_score/02_judge/references/judge-prompt.md` and the rubrics "
           "and tighten them.", "", "Per-test scores: [results-by-test.md](results-by-test.md)", ""]
    OUT_LEADERBOARD.mkdir(parents=True, exist_ok=True)
    (OUT_LEADERBOARD / "leaderboard.md").write_text("\n".join(md), encoding="utf-8")

    by_test = ["# Results by test", "", "Score 0-100 per test; `h` marks a human score, `-` no score yet.", "",
               "| Test | " + " | ".join(r["name"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
    for t in tests:
        cells = []
        for r in rows:
            s = models[r["slug"]]["scores"].get(t.id)
            v = final_score(s) if s and s.get("status") == "scored" else None
            cells.append(fmt(v) + ("h" if s and s.get("human_score") is not None else ""))
        by_test.append(f"| {t.id} | " + " | ".join(cells) + " |")
    (OUT_LEADERBOARD / "results-by-test.md").write_text("\n".join(by_test) + "\n", encoding="utf-8")

    with open(OUT_LEADERBOARD / "leaderboard.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rank", "contestant", "slug", "where", "overall", *cats, "tokens_per_s", "ttft_s", "avg_s",
                    "errors", "refused", "thermal_skipped", "gpu_peak_c", "human_reviewed", "incomplete"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, r["name"], r["slug"], r["where"], fmt(r["overall"], 100, 2),
                        *[fmt(r["per_cat"][c], 100, 2) for c in cats], fmt(r["tok_s"], 1, 1), fmt(r["ttft"], 1, 2),
                        fmt(r["avg_s"], 1, 1), r["errors"], r["refused"], r["thermal"], fmt(r["gpu_peak"], 1, 0),
                        r["reviewed"], len(r["gaps"])])

    gaps = [f"{r['slug']}: {len(r['gaps'])} tests without a final score" for r in rows if r["gaps"]]
    ok = bool(rows) and not gaps
    why = (f"{len(rows)} contestants ranked, every test scored" if ok
           else "no scores" if not rows else "leaderboard is incomplete")
    first = write_check(OUT_LEADERBOARD, ok, why, gaps)
    print(f"  leaderboard: {len(rows)} contestants -> stages/05_leaderboard/output/leaderboard.md")
    try:
        import report
        report.build(cfg)
        print("  report: stages/05_leaderboard/output/report.html")
    except Exception as e:  # noqa: BLE001 - the report is a view; it must not fail the stage
        print(f"  report not built: {type(e).__name__}: {e}")
    print("  check: " + first)
    return first == "pass"
