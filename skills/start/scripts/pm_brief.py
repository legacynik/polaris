#!/usr/bin/env python3
"""pm_brief.py — the /start brief in Beads mode (ADR 0002, lane-pm plan phase 4).

Usage: pm_brief.py --root <vault> --login L [--fixtures <dir> --now <UTC ISO>]
Refreshes the generated cockpit when the KB exists. Fixtures use temporary files.
  WAITING <n>              then one line per item waiting on the founder (oldest first)
  OVERDUE <n>              then the 3 most late
  TOP <id> due <date> — <title>   the first 3 of the ranked ready list
  MINE <id> — <title>      beads in progress assigned to L (live bd only)
  LAST <bead>: <note>      the newest line of L's latest session bead (live bd only)
  NEXT <bead> (<event>, <branch>, <time>): <step>   the newest checkpoint, anyone's (live bd only);
                           `NEXT unreadable: <reason>` when it cannot be read, nothing when there is none
  LANES <n>                then at most 10 lanes: in progress, overdue, then due
  LANES_REST <n>           count omitted from the compact brief
  BACKLOG <repo> (<date>)  then the backlog agent's five digest lines (in, out, blocked, P0, top), per
                           product repo; a product session shows only its repo. Read from
                           <vault>/../polaris_kb/machine/backlog/<repo>/digest.txt (or --backlog-dir);
                           skipped with --fixtures unless --backlog-dir is given (lane-pm phase 7)
  GIT <summary>            last night's main-checkout alignment (hooks/main_align.py, launchd
                           com.polaris.wt-autoclose): aligned, archived, skipped and why;
                           `GIT STALE …` past 36 h, `GIT UNKNOWN …` when the job never wrote one
A failed view prints `PM_ERROR <reason>` and exits 1: never an empty brief. --fixtures skips bd.
"""
import argparse
import json
import os
from datetime import datetime, timezone
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHECKPOINT = "polaris-checkpoint: "  # first line of the comment `scripts/pm.py checkpoint` writes
LANE_CAP = 10
FAR = "9999-12-31"


def _view(root: Path, fixtures, now) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "cockpit.json"
        repo = tmp if fixtures else str(root)  # fixtures never fall back to the live vault
        cmd = [sys.executable, str(root / "scripts" / "pm_view.py"), "--repo", repo]
        kb = root.parent / "polaris_kb"
        if not fixtures and kb.is_dir():
            out = kb / "machine/cockpit/cockpit.json"
            cmd.append("--page")
        else:
            cmd += ["--out", str(out)]
        cmd += (["--fixtures", fixtures] if fixtures else []) + (["--now", now] if now else [])
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        doc = json.loads(out.read_text()) if out.exists() else {}
    if r.returncode != 0 or "error" in doc or not doc:
        raise RuntimeError(doc.get("error") or r.stderr.strip() or "pm_view failed")
    return doc


def _bd(root: Path, *args):
    exe = shutil.which("bd")
    r = subprocess.run([exe, *args], cwd=root, capture_output=True, text=True, timeout=120) if exe else None
    return json.loads(r.stdout or "[]") if r and r.returncode == 0 else []


def _live(root: Path, login: str) -> list:
    lines = [f"MINE {b['id']} — {b.get('title', '')}"
             for b in _bd(root, "list", "--status", "in_progress", "--assignee", login, "--json")]
    sessions = [b for b in _bd(root, "list", "--label", "kind:session", "--all", "--json")
                if b.get("title", "").startswith(f"session @{login} ") and " · " not in b["title"]]
    if sessions:  # a product repo's session (`… · <repo>`) is that repo's LAST, not the vault's
        last = max(sessions, key=lambda b: b["title"])
        notes = [n for n in (last.get("notes") or "").splitlines() if n.strip()]
        if notes:
            lines.append(f"LAST {last['id']}: {notes[-1][:160]}")
    return lines


def _next_step(root: Path, lane_ids=None) -> list:
    """The next step of the newest checkpoint. `bd export` carries every comment in one call."""
    try:
        r = subprocess.run(["bd", "export"], cwd=root, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise ValueError(r.stderr.strip() or f"bd export exit {r.returncode}")
        found = [c for line in r.stdout.splitlines() if line.strip()
                 for bead in [json.loads(line)] if bead.get("status") != "closed"
                 if lane_ids is None or bead.get("id") in lane_ids
                 for c in bead.get("comments") or [] if c["text"].startswith(CHECKPOINT)]
        if not found:
            return []
        def checkpoint_key(comment):
            data = json.loads(comment["text"].splitlines()[0][len(CHECKPOINT):])
            return comment["created_at"], data.get("event") == "phase-closed"

        # Whole-second ties are common when a phase closes; the final receipt supersedes prepared.
        last = sorted(found, key=checkpoint_key)[-1]
        data = json.loads(last["text"].splitlines()[0][len(CHECKPOINT):])
        step = " ".join(data["next"].split())
        return [f"NEXT {last['issue_id']} ({data['event']}, {data['branch']}, {last['created_at']}): {step}"]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [f"NEXT unreadable: {exc}"]


def _lane_lines(doc: dict) -> list:
    lanes = doc.get("lanes") or []
    if not lanes:
        return []
    today = doc.get("generated_at", "")[:10]

    def key(lane):
        due = lane.get("due") or FAR
        return (0 if lane.get("status") == "in_progress" else 1 if due < today else 2, due, lane["id"])

    lines = [f"LANES {len(lanes)}"]
    for lane in sorted(lanes, key=key)[:LANE_CAP]:
        place = f"{lane.get('repo') or '?'}/{lane.get('lane') or '?'}"
        parts = [f"LANE {lane['id']} {lane.get('status') or '?'} {place}"]
        if lane.get("due"):
            parts.append(f"due {lane['due']}")
        if lane.get("branch"):
            parts.append(f"branch {lane['branch']}")
        prs = lane.get("prs") or []
        if prs:
            shown = ",".join(prs[:3]) + (f"+{len(prs) - 3}" if len(prs) > 3 else "")
            parts.append(f"PRs {shown}")
        if lane.get("next"):
            parts.append(f"next {' '.join(str(lane['next']).split())[:100]}")
        lines.append(" · ".join(parts)[:240])
    if len(lanes) > LANE_CAP:
        lines.append(f"LANES_REST {len(lanes) - LANE_CAP}")
    return lines


def _audit_line(doc: dict, repo=None) -> list:
    audit = doc.get("audit")
    if not audit:
        return []
    git = [row for row in audit.get("git", []) if repo is None or row.get("repo") == repo]
    prs = [row for row in audit.get("prs", []) if repo is None or row.get("repo") == repo]
    unknown = [source for source in audit.get("unknown", [])
               if repo is None or source.startswith(f"{repo}/")]
    if repo is None:
        counts = audit["counts"]
    else:
        lost = [row for row in git if not row.get("beads")]
        counts = {"branches": sum(bool(row.get("branch")) for row in lost),
                  "worktrees": sum(bool(row.get("worktree")) for row in lost),
                  "prs": sum(not row.get("beads") for row in prs)}
    if not any(counts.values()) and not unknown:
        return []
    missing = " ".join(f"{key}={value}" for key, value in counts.items())
    return [f"AUDIT unlinked {missing} unknown={','.join(unknown) or '-'}"]


def _backlog_lines(directory, repo=None) -> list:
    """The backlog agent's digest per product repo, with the day it was written."""
    import datetime as dt
    if not directory or not Path(directory).is_dir():
        return []
    lines = []
    for sub in sorted(Path(directory).iterdir()):
        digest = sub / "digest.txt"
        if (repo and sub.name != repo) or not digest.is_file():
            continue
        day = dt.date.fromtimestamp(digest.stat().st_mtime).isoformat()
        lines.append(f"BACKLOG {sub.name} ({day})")
        lines += [f"  {line}" for line in digest.read_text().splitlines()[:5]]
    return lines


STALE_HOURS = 36


def git_line(now: str | None) -> list:
    """The one line the nightly alignment left (hooks/main_align.py), read here and never written."""
    home = Path(os.environ.get("POLARIS_ALIGN_HOME") or Path.home() / ".polaris-git-igiene")
    try:
        line = (home / "summary.txt").read_text().strip().splitlines()[0]
    except (OSError, IndexError):
        return [f"GIT UNKNOWN: no summary in {home} — the nightly job com.polaris.wt-autoclose has not run"]
    try:
        when = datetime.strptime(line.split(" ", 1)[0], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
        at = datetime.fromisoformat(now.replace("Z", "+00:00")) if now else datetime.now(timezone.utc)
        if (at - when).total_seconds() > STALE_HOURS * 3600:
            return [f"GIT STALE (older than {STALE_HOURS} h, the nightly job did not run): {line}"]
    except ValueError:
        return [f"GIT UNKNOWN: unreadable summary: {line[:160]}"]
    return [f"GIT {line}"]


def brief(doc: dict) -> list:
    wait, late = doc["waiting_on_founder"], doc["overdue"]
    lines = [f"WAITING {len(wait)}"]
    lines += [f"  {q['id']} since {q.get('since', '?')} — {q.get('ask') or q.get('title', '')}" for q in wait]
    lines.append(f"OVERDUE {len(late)}")
    lines += [f"  {o['id']} {o.get('days_late', '?')}d late — {o.get('title', '')}" for o in late[:3]]
    lines += [f"TOP {t['id']} due {t.get('due') or '-'} — {t.get('title', '')}" for t in doc.get("top", [])[:3]]
    lines += _lane_lines(doc)
    lines += _audit_line(doc)
    return lines


def selfcheck() -> int:
    doc = {"waiting_on_founder": [{"id": "w1", "since": "2026-11-20", "ask": "decidi"}],
           "overdue": [], "top": [{"id": "t1", "due": "2026-12-02", "title": "x"}]}
    lines = brief(doc)
    assert lines[0] == "WAITING 1" and "w1" in lines[1] and lines[-1].startswith("TOP t1"), lines
    print("pm_brief selfcheck ok")
    return 0


def main(argv=None) -> int:
    if argv is None and sys.argv[1:] == ["--selfcheck"]:
        return selfcheck()
    ap = argparse.ArgumentParser(prog="pm_brief.py")
    ap.add_argument("--root", default=".")
    ap.add_argument("--login", required=True)
    ap.add_argument("--fixtures")
    ap.add_argument("--product-repo", help="repository slug from pm_session.py home")
    ap.add_argument("--product-root", type=Path, help="primary checkout for a product session")
    ap.add_argument("--now")
    ap.add_argument("--backlog-dir", type=Path, help="digest folders of the backlog agent, one per repo")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    backlog = a.backlog_dir or (None if a.fixtures else root.parent / "polaris_kb" / "machine" / "backlog")
    try:
        doc = _view(root, a.fixtures, a.now)
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"PM_ERROR {exc}")
        return 1
    if a.product_root:
        repo = a.product_repo or a.product_root.resolve().name.lower().replace(" ", "-").replace("_", "-")
        lanes = [l for l in doc["lanes"] if l["repo"] == repo]
        lines = _lane_lines({**doc, "lanes": lanes}) + _audit_line(doc, repo)
        if not a.fixtures:
            lines += _next_step(a.product_root)
            if lanes:
                lines += _next_step(root, {lane["id"] for lane in lanes})
        lines += _backlog_lines(backlog, repo)
    else:
        lines = brief(doc) + ([] if a.fixtures else _live(root, a.login) + _next_step(root))
        lines += _backlog_lines(backlog)
    lines += git_line(a.now)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
