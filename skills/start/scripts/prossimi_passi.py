#!/usr/bin/env python3
"""prossimi_passi — the next step of each recent PR of yours: the PR body is the session diary (#801).

    prossimi_passi.py [--days 3] [-R owner/repo]

Reads `gh pr list --author @me`, open and updated in the last days, and prints one line per PR whose
«Prossimo passo:» says something; an open PR with no such line is named, so the gap shows. Read-only;
GitHub unreachable prints `UNKNOWN github` and exits 0: a brief that fails is worse than a thin one.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import date, timedelta

PASSO = re.compile(r"(?im)^\W*(?:prossimo passo|next step)\W*:\W*(.+?)\s*$")
NIENTE = re.compile(r"(?i)^(niente|nessuno|nothing|none|n/?a|-)\W*$")


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True, timeout=20).stdout


def righe(prs: list[dict]) -> list[str]:
    out = []
    for p in prs:
        m = PASSO.search(p.get("body") or "")
        if m and not NIENTE.match(m.group(1).strip("*_ ")):
            out.append(f"#{p['number']} [{p['state'].lower()}] {p['title'][:60]} → {m.group(1).strip('*_ ')}")
        elif not m and p.get("state") == "OPEN":
            out.append(f"#{p['number']} [open] {p['title'][:60]} → nessun «Prossimo passo» nel corpo")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="next steps from your recent PRs")
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("-R", "--repo", default=None)
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args(argv)
    if a.selfcheck:
        prove = [{"number": 1, "title": "t", "state": "MERGED", "body": "Prossimo passo: deploy"},
                 {"number": 2, "title": "t", "state": "MERGED", "body": "Prossimo passo: niente"},
                 {"number": 3, "title": "t", "state": "OPEN", "body": ""}]
        ok = [r.split()[0] for r in righe(prove)] == ["#1", "#3"]
        print(f"prossimi_passi selfcheck: {'ok' if ok else 'FAIL'}")
        return 0 if ok else 1
    dal = (date.today() - timedelta(days=a.days)).isoformat()
    lista = ("pr", "list", "--author", "@me", "--limit", "30", "--json", "number,title,state,body",
             *(["-R", a.repo] if a.repo else []))
    try:  # open PRs are live work whatever their age; merged ones only within the window
        prs = (json.loads(gh(*lista, "--state", "open"))
               + json.loads(gh(*lista, "--state", "merged", "--search", f"updated:>={dal}")))
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as e:
        print(f"UNKNOWN github: prossimi passi non letti ({type(e).__name__})")
        return 0
    for riga in righe(prs):
        print(riga)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
