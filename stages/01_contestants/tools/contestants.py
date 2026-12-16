"""Stage 01: read _shared/models.yaml, check each enabled contestant answers, write the roster.

Run through `python _tools/run_all.py --stage contestants`.
"""
from __future__ import annotations

import time
from datetime import datetime

from common import OUT_CONTESTANTS, all_specs, select, write_check, write_frontmatter
from providers import make_provider

ROSTER = OUT_CONTESTANTS / "contestants.md"


def run(args, cfg) -> bool:
    specs = [s for s in all_specs() if s.get("enabled", True)]
    if not specs:
        print("No enabled contestants in _shared/models.yaml. Set `enabled: true` on the models you want.")
    seen = {}
    for s in specs:
        if s["slug"] in seen:
            raise SystemExit(f"Two contestants share the slug '{s['slug']}': give one a different name or slug.")
        seen[s["slug"]] = s
    specs = select(specs, args.models)
    ready, excluded = [], []
    defaults = cfg.get("contestant_defaults", {})
    for s in specs:
        reason = ""
        if not args.no_ping:
            p = None
            try:
                p = make_provider(s, defaults)
                t0 = time.monotonic()
                if s["local"]:
                    p.ensure_context(1000, cfg)  # LM Studio: load the model now, small window
                p.chat([{"role": "user", "content": "Reply with the single word OK."}], "",
                       max_tokens=int(s.get("ping_max_tokens", 2000)), timeout_s=300)
                print(f"  ready     {s['name']} ({s['provider']}:{s['model']}) answered in {time.monotonic() - t0:.1f}s")
            except Exception as e:  # noqa: BLE001
                reason = f"{type(e).__name__}: {str(e)[:300]}"
                print(f"  EXCLUDED  {s['name']}: {reason}")
            finally:
                if p is not None and s["local"]:
                    p.unload()  # never leave a local model in memory: the next one would pile on top
        else:
            print(f"  listed    {s['name']} (not pinged)")
        if reason:
            excluded.append({"slug": s["slug"], "reason": reason})
        else:
            ready.append(s["slug"])
    rows = ["| Contestant | Slug | Provider | Model | Where | Status |", "|---|---|---|---|---|---|"]
    bad = {e["slug"]: e["reason"] for e in excluded}
    for s in specs:
        status = "ready" if s["slug"] in ready else f"excluded: {bad.get(s['slug'], '')[:120]}"
        rows.append(f"| {s['name']} | `{s['slug']}` | {s['provider']} | `{s['model']}` | "
                    f"{'local' if s['local'] else 'cloud'} | {status} |")
    body = ("# Contestants - who competes this run\n\n"
            "Generated from `_shared/models.yaml` by `python _tools/run_all.py --stage contestants`. Do not edit: "
            "change models.yaml and run the stage again.\n\n" + "\n".join(rows) + "\n")
    write_frontmatter(ROSTER, {"generated": datetime.now().isoformat(timespec="seconds"),
                               "ready": ready, "excluded": excluded}, body)
    ok = bool(ready)
    print("  " + write_check(OUT_CONTESTANTS, ok, "no contestant is ready" if not ok else f"{len(ready)} ready",
                             [f"excluded {e['slug']}: {e['reason']}" for e in excluded]))
    return ok
