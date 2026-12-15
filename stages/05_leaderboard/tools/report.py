#!/usr/bin/env python3
"""Build the visual report: stages/05_leaderboard/output/report.html.

    python stages/05_leaderboard/tools/report.py

One self-contained HTML file (no internet, no libraries): headline numbers, ranking, a score grid per
category, speed, reliability, GPU temperature, hardest tests and your reviews. Every chart has hover
details and a "Data" table under it. Stage 05 rebuilds it after every leaderboard; the control panel's
Report button rebuilds and opens it.
"""
from __future__ import annotations

import csv
import html
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "_tools" / "common.py").exists()) / "_tools"))

from common import OUT_LEADERBOARD, OUT_RUN_LOCAL, load_config  # noqa: E402
from leaderboard import final_score, gather  # noqa: E402

REPORT = OUT_LEADERBOARD / "report.html"

# Sequential blue ramp (light -> dark), from the validated reference palette.
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd",
        "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
DARK_TEXT_FROM = 7  # ramp index from which a cell needs white text (light mode)

e = html.escape


def pct(v, digits=0):
    return "–" if v is None else f"{v * 100:.{digits}f}"


def num(v, digits=1):
    return "–" if v is None else f"{v:,.{digits}f}"


def cell(v):
    """A heatmap cell: colour for light and dark mode (dark mode runs the ramp the other way)."""
    if v is None:
        return '<td class="h na" data-tip="no score yet">–</td>'
    i = min(len(RAMP) - 1, max(0, round(v * (len(RAMP) - 1))))
    j = len(RAMP) - 1 - i
    light_txt = "#ffffff" if i >= DARK_TEXT_FROM else "#191919"
    dark_txt = "#191919" if j <= len(RAMP) - 1 - DARK_TEXT_FROM else "#ffffff"
    return (f'<td class="h" style="--c:{RAMP[i]};--t:{light_txt};--cd:{RAMP[j]};--td:{dark_txt}">'
            f'{pct(v)}</td>')


def short(name: str, n=26) -> str:
    return name if len(name) <= n else name[: n - 1] + "…"


# ---------------------------------------------------------------- SVG pieces

def hbars(items, *, max_value=None, fmt=lambda v: f"{v:.0f}", unit="", width=640, label_w=190):
    """Horizontal bars. items: [(label, value or None, css-class, tooltip)]. One shared baseline."""
    items = list(items)
    vals = [v for _, v, _, _ in items if v is not None]
    if not vals:
        return '<p class="none">No data yet.</p>'
    top = max_value or max(vals) or 1
    row, bar = 34, 20
    plot = width - label_w - 56
    h = row * len(items) + 8
    out = [f'<svg viewBox="0 0 {width} {h}" class="chart" role="img">']
    for k in range(0, 5):  # recessive gridlines
        x = label_w + plot * k / 4
        out.append(f'<line class="grid" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h - 6}"/>')
    for i, (label, v, cls, tip) in enumerate(items):
        y = i * row + 6
        out.append(f'<g class="hit" data-tip="{e(tip)}"><rect x="0" y="{y - 4}" width="{width}" height="{row}" fill="transparent"/>')
        out.append(f'<text class="lbl" x="{label_w - 10}" y="{y + bar / 2 + 4.5}" text-anchor="end">{e(short(label, int(label_w / 7.6)))}</text>')
        if v is None:
            out.append(f'<text class="val" x="{label_w + 4}" y="{y + bar / 2 + 4.5}">no data</text></g>')
            continue
        w = max(0.0, plot * v / top)
        r = min(4, w)
        out.append(f'<path class="{cls}" d="M{label_w},{y} h{max(0, w - r):.1f} a{r},{r} 0 0 1 {r},{r} v{bar - 2 * r} '
                   f'a{r},{r} 0 0 1 -{r},{r} h-{max(0, w - r):.1f} z"/>')
        out.append(f'<text class="val" x="{label_w + w + 8:.1f}" y="{y + bar / 2 + 4.5}">{e(fmt(v))}{unit}</text></g>')
    out.append(f'<line class="axis" x1="{label_w}" y1="0" x2="{label_w}" y2="{h - 6}"/></svg>')
    return "".join(out)


def scatter(points, width=640, height=300):
    """points: [(name, x tokens/s, y score 0-1, css-class)]"""
    pts = [p for p in points if p[1] and p[2] is not None]
    if len(pts) < 2:
        return '<p class="none">Needs speed and scores for at least two contestants.</p>'
    L, R, T, B = 48, 20, 14, 40
    xmax = max(p[1] for p in pts) * 1.12
    sx = lambda v: L + (width - L - R) * v / xmax  # noqa: E731
    sy = lambda v: T + (height - T - B) * (1 - v)  # noqa: E731
    out = [f'<svg viewBox="0 0 {width} {height}" class="chart" role="img">']
    for k in range(0, 5):
        y = sy(k / 4)
        out.append(f'<line class="grid" x1="{L}" y1="{y:.1f}" x2="{width - R}" y2="{y:.1f}"/>'
                   f'<text class="tick" x="{L - 8}" y="{y + 4:.1f}" text-anchor="end">{k * 25}</text>')
    for k in range(0, 5):
        v = xmax * k / 4
        out.append(f'<text class="tick" x="{sx(v):.1f}" y="{height - B + 18}" text-anchor="middle">{v:.0f}</text>')
    out.append(f'<line class="axis" x1="{L}" y1="{height - B}" x2="{width - R}" y2="{height - B}"/>')
    out.append(f'<text class="tick" x="{(L + width - R) / 2}" y="{height - 6}" text-anchor="middle">tokens per second (faster →)</text>')
    out.append(f'<text class="tick" x="12" y="{T + 4}" transform="rotate(-90 12 {T + 4})" text-anchor="end">overall score</text>')
    for name, x, y, cls in pts:
        cx, cy = sx(x), sy(y)
        out.append(f'<g class="hit" data-tip="{e(name)}: {pct(y, 1)} points at {x:.1f} tokens/s">'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="14" fill="transparent"/>'
                   f'<circle class="{cls} ring" cx="{cx:.1f}" cy="{cy:.1f}" r="5.5"/>'
                   + (f'<text class="lbl" x="{cx - 10:.1f}" y="{cy + 4:.1f}" text-anchor="end">{e(short(name, 22))}</text></g>'
                      if cx > width * 0.62 else f'<text class="lbl" x="{cx + 10:.1f}" y="{cy + 4:.1f}">{e(short(name, 22))}</text></g>'))
    return "".join(out) + "</svg>"


def gpu_line(rows, safety, width=640, height=220):
    pts = [(r["t"], r["c"]) for r in rows if r["c"] is not None]
    if len(pts) < 2:
        return '<p class="none">No GPU readings (only local runs record them).</p>'
    L, R, T, B = 40, 96, 12, 30
    t0, t1 = pts[0][0], pts[-1][0]
    span = max(1.0, (t1 - t0).total_seconds())
    lo = min(30, min(c for _, c in pts) - 5)
    hi = max(float(safety.get("critical_c", 90)) + 5, max(c for _, c in pts) + 3)
    sx = lambda t: L + (width - L - R) * (t - t0).total_seconds() / span  # noqa: E731
    sy = lambda c: T + (height - T - B) * (1 - (c - lo) / (hi - lo))  # noqa: E731
    out = [f'<svg viewBox="0 0 {width} {height}" class="chart" role="img">']
    step = 10 if hi - lo > 30 else 5
    c = int(lo // step * step + step)
    while c < hi:
        out.append(f'<line class="grid" x1="{L}" y1="{sy(c):.1f}" x2="{width - R}" y2="{sy(c):.1f}"/>'
                   f'<text class="tick" x="{L - 6}" y="{sy(c) + 4:.1f}" text-anchor="end">{c}°</text>')
        c += step
    for key, name in (("pause_c", "pause"), ("critical_c", "cut-off")):
        v = float(safety.get(key, 85 if key == "pause_c" else 90))
        out.append(f'<line class="ref" x1="{L}" y1="{sy(v):.1f}" x2="{width - R}" y2="{sy(v):.1f}"/>'
                   f'<text class="tick" x="{width - R + 6}" y="{sy(v) + 4:.1f}">{name} {v:.0f}°</text>')
    # thin the series to ~400 points so the file stays small
    stride = max(1, len(pts) // 400)
    thin = [max(pts[i:i + stride], key=lambda p: p[1]) for i in range(0, len(pts), stride)]
    path = " ".join(f"{'M' if i == 0 else 'L'}{sx(t):.1f},{sy(c):.1f}" for i, (t, c) in enumerate(thin))
    out.append(f'<path class="line s1" d="{path}"/>')
    peak = max(pts, key=lambda p: p[1])
    out.append(f'<g class="hit" data-tip="peak {peak[1]:.0f}°C at {peak[0]:%H:%M:%S}"><circle cx="{sx(peak[0]):.1f}" '
               f'cy="{sy(peak[1]):.1f}" r="12" fill="transparent"/><circle class="s1 ring" cx="{sx(peak[0]):.1f}" '
               f'cy="{sy(peak[1]):.1f}" r="4.5"/></g>')
    out.append(f'<text class="tick" x="{L}" y="{height - 8}">{t0:%H:%M}</text>'
               f'<text class="tick" x="{width - R}" y="{height - 8}" text-anchor="end">{t1:%H:%M}</text>')
    return "".join(out) + "</svg>"


def table(head, rows, num_from=1):
    h = "".join(f'<th class="{"n" if i >= num_from else ""}">{e(x)}</th>' for i, x in enumerate(head))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i >= num_from else ""}">{x}</td>' for i, x in enumerate(r)) + "</tr>"
                   for r in rows)
    return f'<table class="data"><tr>{h}</tr>{body}</table>'


def data_view(head, rows, num_from=1):
    return f'<details class="dv"><summary>Data</summary>{table(head, rows, num_from)}</details>'


def chip(n, kind_bad="crit"):
    if not n:
        return '<span class="chip good">✓ 0</span>'
    return f'<span class="chip {kind_bad}">{"✕" if kind_bad == "crit" else "!"} {n}</span>'


# ---------------------------------------------------------------- the report

def build(cfg=None) -> Path:
    cfg = cfg or load_config()
    g = gather(cfg)
    tests, cats, models, rows = g["tests"], g["cats"], g["models"], g["rows"]
    ranked = [r for r in rows if r["overall"] is not None]
    judge = cfg.get("judge", {})
    judge_name = {"claude_code": "Claude (subscription)", "anthropic": "Claude (API)"}.get(judge.get("provider"),
                                                                                      judge.get("provider", "–"))
    where_cls = lambda r: "s1" if r["where"] == "cloud" else "s2"  # noqa: E731
    n_answers = sum(len(m["meta"]) for m in models.values())
    expected = len(tests) * len(models)
    total_secs = sum(r2.get("seconds") or 0 for m in models.values() for r2 in m["meta"].values())
    errors = sum(r["errors"] + r["refused"] for r in rows)
    fastest = max((r for r in rows if r["tok_s"]), key=lambda r: r["tok_s"], default=None)
    reviewed = sum(r["reviewed"] for r in rows)
    winner = ranked[0] if ranked else None

    S = []  # sections
    # -- KPI row
    tiles = [
        ("Contestants", f"{len(rows)}", f"{sum(r['where'] == 'cloud' for r in rows)} cloud · {sum(r['where'] == 'local' for r in rows)} local"),
        ("Answers", f"{n_answers}", f"of {expected} expected"),
        ("Fastest", f"{fastest['tok_s']:.0f} tok/s" if fastest else "–", e(fastest["name"]) if fastest else ""),
        ("Problems", f"{errors}", "errors, timeouts, refusals"),
        ("Run time", f"{total_secs / 3600:.1f} h" if total_secs >= 3600 else f"{total_secs / 60:.0f} min", "answering only"),
        ("You reviewed", f"{reviewed}", "answers spot-checked"),
    ]
    hero = (f'<div class="hero"><div class="lab">Winner</div><div class="big">{e(winner["name"])}</div>'
            f'<div class="sub"><b>{pct(winner["overall"], 1)}</b> / 100 overall · {winner["where"]}</div></div>'
            if winner else '<div class="hero"><div class="lab">Winner</div><div class="big">–</div><div class="sub">no scores yet</div></div>')
    S.append(f'<section class="kpis">{hero}<div class="tiles">' + "".join(
        f'<div class="tile"><div class="lab">{l}</div><div class="v">{v}</div><div class="sub">{s}</div></div>' for l, v, s in tiles)
        + "</div></section>")

    legend = ('<div class="legend"><span><i class="sw s1"></i>cloud</span><span><i class="sw s2"></i>local</span></div>')

    # -- ranking
    items = [(r["name"], r["overall"] * 100 if r["overall"] is not None else None, where_cls(r),
              f"{r['name']}: {pct(r['overall'], 1)} overall ({r['where']})" + (" · incomplete" if r["gaps"] else ""))
             for r in rows]
    S.append(f'<section><h2>Overall ranking</h2><p class="cap">Score out of 100 · mean of the category scores</p>{legend}'
             + hbars(items, max_value=100, fmt=lambda v: f"{v:.1f}")
             + data_view(["Contestant", "Where", "Overall", "Tests without a score"],
                         [[e(r["name"]), r["where"], pct(r["overall"], 1), len(r["gaps"])] for r in rows]) + "</section>")

    # -- category grid + best per category
    short_cat = {c: {"summarization": "summaries"}.get(c, c.replace("-", " ")) for c in cats}
    grid = ('<div class="scroll"><table class="heat"><tr><th></th>' + "".join(f"<th>{e(short_cat[c])}</th>" for c in cats) + "</tr>"
            + "".join(f'<tr><th class="rowh">{e(short(r["name"]))}</th>' + "".join(cell(r["per_cat"][c]) for c in cats) + "</tr>"
                      for r in rows) + "</table></div>")
    best = []
    for c in cats:
        scored = [r for r in rows if r["per_cat"][c] is not None]
        if scored:
            b = max(scored, key=lambda r: r["per_cat"][c])
            best.append(f'<div class="best"><span class="c">{e(short_cat[c])}</span><b>{e(short(b["name"], 30))}</b>'
                        f'<span class="n">{pct(b["per_cat"][c])}</span></div>')
    S.append(f'<section><h2>Scores by category</h2><p class="cap">0-100 · <span class="lo">darker</span><span class="do">brighter</span> = better</p>{grid}'
             f'<h3>Best in each category</h3><div class="bestgrid">{"".join(best) or "<p class=none>No scores yet.</p>"}</div></section>')

    # -- speed
    sp = sorted(rows, key=lambda r: -(r["tok_s"] or 0))
    tp = sorted(rows, key=lambda r: (r["avg_s"] is None, r["avg_s"] or 0))
    S.append('<section><h2>Speed</h2><div class="two">'
             '<div><h3>Tokens per second</h3><p class="cap">median · higher is faster</p>'
             + hbars([(r["name"], r["tok_s"], where_cls(r), f"{r['name']}: {num(r['tok_s'])} tokens/s") for r in sp],
                     fmt=lambda v: f"{v:.0f}", width=520, label_w=160) + "</div>"
             '<div><h3>Seconds per test</h3><p class="cap">average · lower is faster</p>'
             + hbars([(r["name"], r["avg_s"], where_cls(r), f"{r['name']}: {num(r['avg_s'])} s per test") for r in tp],
                     fmt=lambda v: f"{v:.0f}", unit=" s", width=520, label_w=160) + "</div></div>"
             + legend
             + data_view(["Contestant", "Tokens/s", "First token (s)", "Seconds per test", "Output tokens"],
                         [[e(r["name"]), num(r["tok_s"]), num(r["ttft"], 2), num(r["avg_s"]), f"{r['out_tokens']:,}"] for r in rows])
             + "</section>")

    # -- score vs speed
    S.append('<section><h2>Score vs speed</h2><p class="cap">top right = fast and good</p>' + legend
             + scatter([(r["name"], r["tok_s"], r["overall"], where_cls(r)) for r in rows]) + "</section>")

    # -- reliability
    rel = [[e(r["name"]), str(len(models[r["slug"]]["meta"]) - r["errors"] - r["refused"] - r["thermal"]),
            chip(r["errors"]), chip(r["refused"], "warn"), chip(r["thermal"], "warn"), chip(r["ran_code"], "warn"),
            f'{r["gpu_peak"]:.0f}°C' if r["gpu_peak"] is not None else "–"] for r in rows]
    S.append('<section><h2>Reliability</h2><p class="cap">✓ none · ! worth a look · ✕ failed answers (scored 0)</p>'
             + table(["Contestant", "Good answers", "Errors / timeouts", "Refusals", "Heat skips", "Ran code", "GPU peak"], rel)
             + "</section>")

    # -- GPU
    log = OUT_RUN_LOCAL / "_logs" / "gpu-temps.csv"
    gpu_rows = []
    if log.exists():
        with open(log, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    gpu_rows.append({"t": datetime.fromisoformat(r["time"]), "c": float(r["temp_c"]) if r.get("temp_c") else None})
                except (ValueError, KeyError):
                    continue
    if gpu_rows:
        temps = [r["c"] for r in gpu_rows if r["c"] is not None]
        safety = cfg.get("safety", {})
        over_pause = sum(1 for t in temps if t >= float(safety.get("pause_c", 85)))
        S.append('<section><h2>GPU temperature</h2><p class="cap">local runs · dashed lines = heat limits</p>'
                 f'<div class="mini"><div><b>{max(temps):.0f}°C</b> peak</div><div><b>{statistics.mean(temps):.0f}°C</b> average</div>'
                 f'<div><b>{over_pause}</b> readings at pause level or above</div><div><b>{len(temps)}</b> readings</div></div>'
                 + gpu_line(gpu_rows, safety) + "</section>")

    # -- hardest tests
    per_test = []
    for t in tests:
        vals = []
        for m in models.values():
            s = m["scores"].get(t.id)
            v = final_score(s) if s and s.get("status") == "scored" else None
            if v is not None:
                vals.append(v)
        per_test.append((t, sum(vals) / len(vals) if vals else None))
    hard = sorted((p for p in per_test if p[1] is not None), key=lambda p: p[1])[:8]
    S.append('<section><h2>Hardest tests</h2><p class="cap">average score across all contestants · lowest 8</p>'
             + hbars([(t.id, v * 100, "s1", f"{t.id}: {v * 100:.0f} average") for t, v in hard], max_value=100)
             + '<details class="dv"><summary>All tests, every contestant</summary><div class="scroll"><table class="heat small">'
             + "<tr><th></th>" + "".join(f"<th>{e(short(r['name'], 16))}</th>" for r in rows) + "</tr>"
             + "".join(f'<tr><th class="rowh">{e(t.id)}</th>' + "".join(
                 cell(final_score(models[r["slug"]]["scores"][t.id]) if t.id in models[r["slug"]]["scores"]
                      and models[r["slug"]]["scores"][t.id].get("status") == "scored" else None) for r in rows) + "</tr>"
                 for t in tests) + "</table></div></details></section>")

    # -- review
    gap_rows = [r for r in rows if r["reviewed"]]
    review_html = ('<p class="none">No spot-checks yet. Score a few answers in the panel (Results → Spot-check).</p>' if not gap_rows else
                   hbars([(r["name"], r["judge_gap"] * 100, "s1", f"{r['name']}: {r['reviewed']} reviewed, judge off by "
                           f"{r['judge_gap'] * 100:.1f} points on average") for r in gap_rows], fmt=lambda v: f"{v:.1f}"))
    S.append(f'<section><h2>Judge vs you</h2><p class="cap">average gap between your score and the judge\'s · lower = you agree</p>'
             f'<div class="mini"><div><b>{reviewed}</b> answers reviewed</div><div><b>{e(judge_name)}</b> judge</div></div>'
             f'{review_html}</section>')

    page = PAGE.format(date=f"{datetime.now():%d %b %Y, %H:%M}", n_tests=len(tests), n_cats=len(cats),
                       n_models=len(rows), judge=e(judge_name), body="\n".join(S))
    OUT_LEADERBOARD.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(page, encoding="utf-8")
    return REPORT


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI-Tester report</title>
<style>
:root {{ color-scheme:light; --page:#f9f9f9; --surface:#ffffff; --ink:#191919; --ink2:#666666; --grid:#e7e7e7; --axis:#c2c2c2;
  --border:rgba(11,11,11,.10); --s1:#257de0; --s2:#f47230; --good:#0aac23; --warn:#fbb315; --crit:#dc3c3d; --na:#efefef; }}
@media (prefers-color-scheme: dark) {{ :root {{ color-scheme:dark; --page:#0b0b0b; --surface:#191919; --ink:#efefef; --ink2:#9c9c9c;
  --grid:#303030; --axis:#474747; --border:rgba(255,255,255,.10); --s1:#338ced; --s2:#e76624; --na:#262626; }}
  td.h {{ background:var(--cd) !important; color:var(--td) !important; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--page); color:var(--ink); font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; }}
.wrap {{ max-width:1000px; margin:0 auto; padding:36px 24px 60px; }}
header h1 {{ font-size:24px; margin:0; letter-spacing:-.02em; }} header p {{ color:var(--ink2); margin:4px 0 24px; }}
section {{ background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:22px 24px; margin-bottom:16px; }}
h2 {{ font-size:16px; margin:0; }} h3 {{ font-size:13.5px; margin:16px 0 0; }} .cap {{ color:var(--ink2); font-size:12.5px; margin:2px 0 12px; }}
.kpis {{ display:grid; grid-template-columns:1.1fr 2fr; gap:22px; align-items:center; }}
@media (max-width:760px) {{ .kpis, .two {{ grid-template-columns:1fr !important; }} }}
.hero .lab, .tile .lab {{ color:var(--ink2); font-size:12.5px; }} .hero .big {{ font-size:34px; font-weight:650; line-height:1.15; letter-spacing:-.02em; overflow-wrap:anywhere; }}
.hero .sub {{ color:var(--ink2); margin-top:4px; }} .hero .sub b {{ color:var(--ink); font-size:20px; }}
.tiles {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }}
.tile {{ border:1px solid var(--border); border-radius:10px; padding:10px 12px; }} .tile .v {{ font-size:20px; font-weight:600; }}
.tile .sub {{ color:var(--ink2); font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
svg.chart {{ width:100%; height:auto; display:block; font-size:12.5px; }}
.grid {{ stroke:var(--grid); stroke-width:1; }} .axis {{ stroke:var(--axis); stroke-width:1; }}
.ref {{ stroke:var(--ink2); stroke-width:1.5; stroke-dasharray:6 4; }}
.lbl {{ fill:var(--ink); }} .val {{ fill:var(--ink); font-weight:600; }} .tick {{ fill:var(--ink2); font-size:11.5px; }}
path.s1, circle.s1 {{ fill:var(--s1); }} path.s2, circle.s2 {{ fill:var(--s2); }}
.line {{ fill:none !important; stroke:var(--s1); stroke-width:2; stroke-linejoin:round; stroke-linecap:round; }}
.ring {{ stroke:var(--surface); stroke-width:2; }}
.hit:hover path, .hit:hover circle.ring {{ opacity:.8; }}
.legend {{ display:flex; gap:16px; font-size:12.5px; color:var(--ink2); margin:0 0 6px; }}
.legend span {{ display:inline-flex; gap:6px; align-items:center; }} .sw {{ width:10px; height:10px; border-radius:3px; display:inline-block; }}
.sw.s1 {{ background:var(--s1); }} .sw.s2 {{ background:var(--s2); }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; }}
.scroll {{ overflow-x:auto; }}
table.heat {{ border-collapse:separate; border-spacing:2px; font-size:12.5px; }}
table.heat th {{ color:var(--ink2); font-weight:500; padding:4px 4px; text-align:center; line-height:1.25; max-width:84px; vertical-align:bottom; }}
.do {{ display:none; }} @media (prefers-color-scheme: dark) {{ .do {{ display:inline; }} .lo {{ display:none; }} }}
table.heat th.rowh {{ text-align:right; color:var(--ink); white-space:nowrap; max-width:none; }}
td.h {{ background:var(--c); color:var(--t); text-align:center; min-width:52px; padding:7px 6px; border-radius:4px;
  font-variant-numeric:tabular-nums; font-weight:600; }}
td.h.na {{ background:var(--na) !important; color:var(--ink2) !important; font-weight:400; }}
table.heat.small td.h {{ min-width:46px; padding:4px; font-size:11.5px; }}
.bestgrid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(220px,1fr)); gap:6px 18px; margin-top:8px; }}
.best {{ display:flex; gap:8px; align-items:baseline; border-bottom:1px solid var(--grid); padding:5px 0; }}
.best .c {{ color:var(--ink2); width:96px; flex:none; font-size:12.5px; }} .best b {{ flex:1; font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.best .n {{ font-variant-numeric:tabular-nums; color:var(--ink2); }}
table.data {{ width:100%; border-collapse:collapse; font-size:13px; }}
table.data th, table.data td {{ text-align:left; padding:7px 8px; border-bottom:1px solid var(--grid); }}
table.data th {{ color:var(--ink2); font-weight:500; font-size:12px; }} table.data .n {{ text-align:right; font-variant-numeric:tabular-nums; }}
.chip {{ display:inline-block; font-size:12px; font-weight:600; padding:1px 8px; border-radius:999px; border:1px solid var(--border); }}
.chip.good {{ color:var(--ink2); }} .chip.good::first-letter {{ color:var(--good); }}
.chip.warn {{ box-shadow:inset 3px 0 0 var(--warn); }} .chip.crit {{ box-shadow:inset 3px 0 0 var(--crit); }}
.mini {{ display:flex; gap:28px; flex-wrap:wrap; margin:4px 0 12px; color:var(--ink2); font-size:13px; }} .mini b {{ color:var(--ink); font-size:17px; margin-right:4px; }}
details.dv {{ margin-top:10px; }} details.dv summary {{ cursor:pointer; color:var(--ink2); font-size:12.5px; }}
.none {{ color:var(--ink2); }}
#tip {{ position:fixed; pointer-events:none; background:var(--ink); color:var(--surface); padding:6px 10px; border-radius:8px;
  font-size:12.5px; display:none; max-width:320px; z-index:9; }}
footer {{ color:var(--ink2); font-size:12px; text-align:center; margin-top:20px; }}
@media print {{ body {{ background:#fff; }} section {{ break-inside:avoid; }} details.dv {{ display:none; }} }}
</style></head>
<body><div class="wrap">
<header><h1>AI-Tester report</h1><p>{date} · {n_models} contestants · {n_tests} tests in {n_cats} categories · judge: {judge}</p></header>
{body}
<footer>Generated by stages/05_leaderboard/tools/report.py from the files in stages/ · hover any bar or dot for details</footer>
</div><div id="tip"></div>
<script>
const tip = document.getElementById("tip");
document.addEventListener("mousemove", ev => {{
  const g = ev.target.closest("[data-tip]");
  if (!g) {{ tip.style.display = "none"; return; }}
  tip.textContent = g.dataset.tip; tip.style.display = "block";
  const x = Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 8);
  tip.style.left = x + "px"; tip.style.top = (ev.clientY + 14) + "px";
}});
</script></body></html>
"""

if __name__ == "__main__":
    path = build()
    print(f"report -> {path}")
