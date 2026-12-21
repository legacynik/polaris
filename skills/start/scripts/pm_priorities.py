#!/usr/bin/env python3
"""pm_priorities.py — the work order, computed now from the live sources; nothing is stored.

Usage: pm_priorities.py --root <vault> [--fixtures <dir> --now <UTC ISO>]
Lane-pm plan 5B.live (founder 2026-12-09: «serve un sistema di priorità che non si aggiorna in modo
statico»). Replaces the hand-kept `## Active Priorities` of state/current.md in Beads mode.

Prints at most 7 ranked lines, `<n>. <source id> — <title> · <why> [<source>]`, in ADR 0002's order:
waiting on the founder (oldest first), overdue (the 3 most late; `OVERDUE <n> more` after the list), open PRs with a red check, then
ready work (due, goal Target date, priority). Sources are read one by one through the vault's
`scripts/pm_view_sources.py`: one that fails prints `UNKNOWN <source>: <reason>` after the list, and
the rest still ranks. polaris-os runs its CI locally, so its CI is always UNKNOWN, never green.
Exit 0 with at least one source read; exit 1 when every work source failed — never «nothing to do».
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

CAP = 7
OVERDUE_CAP = 3  # as pm_brief: 30 epics without dates must not hide all live work
EMPTY = {"beads": [], "goals": {}, "prs": {"merged": [], "waiting": []}, "last_push": None}
WORK_SOURCES = ("beads", "goals", "prs", "ci")
LOCAL_NOTE = "Actions disabled, CI runs locally (scripts/ci_local.py)"
CI_FIELDS = "number,title,statusCheckRollup"
CI_LIMIT = 100


def local_ci(root: Path) -> str:
    """The «CI runs locally» notice, naming the repo the vault's config.yml declares as its tracker."""
    try:
        found = re.search(r"^\s*github_repo:\s*(\S+)", (root / "config.yml").read_text(), re.M)
    except OSError:
        found = None
    return f"UNKNOWN ci {found.group(1)}: {LOCAL_NOTE}" if found else f"UNKNOWN ci: {LOCAL_NOTE}"


def _vault(root: Path):
    sys.path.insert(0, str(root / "scripts"))
    import pm_view  # noqa: E402  (the vault's generator: one ranking, never a second one)
    import pm_view_sources  # noqa: E402
    return pm_view, pm_view_sources


def _read_ci(src, fixtures):
    """Open PRs of the Step-3 repo with their checks; a fixture dir must carry ci.json."""
    if fixtures:
        path = Path(fixtures, "ci.json")
        if not path.exists():
            raise src.SourceError("no ci.json fixture")
        rows = json.loads(path.read_text())
    else:
        rows = json.loads(src._checked(["gh", "pr", "list", "-R", src.STEP3_REPO, "--state", "open",
                                        "--json", CI_FIELDS, "--limit", str(CI_LIMIT)]))
    if len(rows) >= CI_LIMIT:
        raise src.SourceError(f"open PR list hit the {CI_LIMIT} limit: red CI may be missing")
    return rows


def _red_checks(pr: dict) -> list:
    bad = {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED"}
    return sorted({c.get("name") or c.get("context") or "?" for c in pr.get("statusCheckRollup") or []
                   if (c.get("conclusion") or c.get("state") or "").upper() in bad})


def _load(root: Path, fixtures):
    view, src = _vault(root)
    inputs, errors = src.load_inputs(str(root), fixtures)
    failed = {e.split(":", 1)[0]: e.split(":", 1)[1].strip() for e in errors}
    try:
        inputs["ci"] = _read_ci(src, fixtures)
    except (src.SourceError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        failed["ci"], inputs["ci"] = str(exc), []
    for name, empty in EMPTY.items():
        inputs.setdefault(name, empty)
    return view, src, inputs, failed


def _founder_rows(doc: dict) -> list:
    return [(q["id"], q.get("title") or q.get("ask") or "",
             f"waiting on you since {q.get('since', '?')}: {(q.get('ask') or 'decidi')[:80]}",
             "github" if "#" in q["id"] else "beads") for q in doc["waiting_on_founder"]]


def _overdue_rows(doc: dict) -> list:
    rows = []
    for o in doc["overdue"]:
        goal = "#" in o["id"]
        why = (f"goal past its Target date by {o.get('days_late')}d" if goal
               else f"overdue {o.get('days_late')}d (due {o.get('due')})")
        rows.append((o["id"], o.get("title") or "", why, "github" if goal else "beads"))
    return rows


def _ci_rows(prs: list, repo: str) -> list:
    return [(f"{repo}#{p['number']}", p.get("title") or "", "CI red: " + ", ".join(red), "github")
            for p in sorted(prs, key=lambda p: p["number"]) if (red := _red_checks(p))]


def _ready_rows(doc: dict) -> list:
    return [(r["id"], r.get("title") or "",
             f"ready, due {r['due']}" if r.get("due") else "ready, no due date", "beads")
            for r in doc["ready"]]


def rank(doc: dict, ci: list, repo: str) -> list:
    rows, seen = [], set()
    for row in _founder_rows(doc) + _overdue_rows(doc)[:OVERDUE_CAP] + _ci_rows(ci, repo) + _ready_rows(doc):
        if row[0] not in seen:
            seen.add(row[0])
            rows.append(row)
    flat = lambda text, width=None: " ".join(str(text).split())[:width]  # noqa: E731 — no field adds a line
    return [f"{n}. {flat(i)} — {flat(t, 90)} · {flat(why)} [{s}]" for n, (i, t, why, s) in enumerate(rows[:CAP], 1)]


def _clock(now):
    if now:
        return dt.datetime.fromisoformat(now.replace("Z", "+00:00"))
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def selfcheck() -> int:
    doc = {"waiting_on_founder": [{"id": "w1", "since": "2026-11-20", "ask": "decidi"}],
           "overdue": [{"id": "o1", "title": "late", "due": "2026-11-28", "days_late": 3}],
           "ready": [{"id": f"r{n}", "title": "x", "due": "2026-12-20"} for n in range(9)]}
    ci = [{"number": 7, "title": "pr", "statusCheckRollup": [{"name": "t", "conclusion": "FAILURE"}]}]
    lines = rank(doc, ci, "o/r")
    assert len(lines) == CAP and lines[0].startswith("1. w1 ") and "[beads]" in lines[0], lines
    assert "o/r#7" in lines[2] and "CI red: t" in lines[2], lines
    print("pm_priorities selfcheck ok")
    return 0


def main(argv=None) -> int:
    if argv is None and sys.argv[1:] == ["--selfcheck"]:
        return selfcheck()
    ap = argparse.ArgumentParser(prog="pm_priorities.py")
    ap.add_argument("--root", default=".")
    ap.add_argument("--fixtures")
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        view, src, inputs, failed = _load(root, a.fixtures)
        doc = view.build({k: inputs[k] for k in EMPTY}, _clock(a.now))
    except (ImportError, OSError, KeyError, ValueError, TypeError) as exc:
        print(f"UNKNOWN priorities: {exc}")
        return 1
    if all(s in failed for s in WORK_SOURCES):
        print("\n".join(f"UNKNOWN {s}: {failed[s]}" for s in WORK_SOURCES))
        return 1
    report(doc, rank(doc, inputs["ci"], src.STEP3_REPO), failed, local_ci(root))
    return 0


def report(doc: dict, lines: list, failed: dict, local: str) -> None:
    print(f"PRIORITIES computed {doc['generated_at']} — {len(lines)} lines")
    more = len(doc["overdue"]) - OVERDUE_CAP
    tail = [f"OVERDUE {more} more (bd list --overdue; epics past their Target date)"] if more > 0 else []
    print("\n".join(lines + tail + [f"UNKNOWN {s}: {' '.join(failed[s].split())}" for s in sorted(failed)] + [local]))


if __name__ == "__main__":
    sys.exit(main())
