#!/usr/bin/env python3
"""board_cycle — the current cycle on the repo's board: stories In ciclo, their scopes, owner, status.

Discovered at run time, nothing hardcoded (story's references/board.md): the GitHub Project linked
to the repo (several → `board: {owner, number}` in config.yml), its fields by name. A board with
`Tipo` and `Ciclo` prints

    CYCLE <title> <start>..<end>            (or `CYCLE current` when no story carries dates)
    STORY #N «title» owner=@a,@b status=<Status, else Stato story>
      SCOPE #M «title» owner=@x status=<Stato scope, else Status, else open/closed>

A story is in the cycle when its `Stato story` is `In ciclo` or its `Ciclo` iteration covers today;
its scopes are its sub-issues. Then what waits, so nobody chases it (story's references/percorso.md):

    PENDING #N «title» next=<first unticked Percorso step> from=<@login (what) | none>
    PENDING #N «title» next=proposta da approvare from=<assignees, else owner>   (label story-proposta)

A story whose Status is Done or whose Stato story is Fatta (or the older Rilasciata, Non scelta) waits on nobody.

No board, no such fields, or gh failing → one `BOARD none reason=…` line (PENDING lines still follow
when the board has `Tipo`), exit 0: start keeps its older view. Read-only.

    python3 board_cycle.py --repo-root . [--today YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

PERCORSO = re.compile(r"^## Percorso[ \t]*\n((?:.*\n?)*?)(?=^## |\Z)", re.M)
UNTICKED = re.compile(r"^- \[ \] (.+?)(?:\s+—\s+attende\s+(.+))?\s*$", re.M)
PROPOSED = "story-proposta"
MAX_PENDING = 10
FINISHED = ("Fatta", "Rilasciata", "Non scelta")
BOARD_KEY = re.compile(r"^board:\s*\n?((?:[ \t]+\S.*\n?)+|\{.*\})", re.M)


class NoBoard(Exception):
    pass


def gh(root: Path, *args: str):
    try:
        r = subprocess.run(["gh", *args], cwd=root, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise NoBoard(f"gh failed: {e}") from e
    if r.returncode != 0:
        raise NoBoard(f"gh failed: {(r.stderr or r.stdout).strip()[:120]}")
    return json.loads(r.stdout or "null")


def configured_board(root: Path) -> tuple[str, int] | None:
    for rel in ("_polaris/config.yml", "config.yml"):
        cfg = root / rel
        hit = BOARD_KEY.search(cfg.read_text(errors="replace")) if cfg.is_file() else None
        if hit:
            owner = re.search(r"owner:\s*([\w.-]+)", hit.group(1))
            number = re.search(r"number:\s*(\d+)", hit.group(1))
            if owner and number:
                return owner.group(1), int(number.group(1))
    return None


def board(root: Path) -> tuple[str, str, int]:
    repo = gh(root, "repo", "view", "--json", "nameWithOwner,owner,projectsV2")
    nodes = [n for n in (repo.get("projectsV2") or {}).get("Nodes") or [] if not n.get("closed")]
    if not nodes:
        raise NoBoard("no board linked")
    if len(nodes) == 1:
        return repo["nameWithOwner"], repo["owner"]["login"], int(nodes[0]["number"])
    chosen = configured_board(root)
    if not chosen:
        raise NoBoard("several boards, no board: key in config.yml")
    return repo["nameWithOwner"], chosen[0], chosen[1]


def iteration_span(value) -> tuple[str, dt.date, dt.date] | None:
    if not isinstance(value, dict) or not value.get("startDate"):
        return None
    start = dt.date.fromisoformat(value["startDate"])
    return value.get("title") or "", start, start + dt.timedelta(days=int(value.get("duration") or 14) - 1)


def owners(logins) -> str:
    names = [a if isinstance(a, str) else a.get("login", "") for a in logins or []]
    return ",".join(f"@{n}" for n in names if n) or "none"


def cycle_lines(repo: str, items: list[dict], subs, today: dt.date) -> list[str]:
    """The cycle header, then each story in the cycle and its scopes; `subs(repo, n)` lists sub-issues."""
    by_number = {(i.get("content") or {}).get("number"): i for i in items}
    stories, header = [], None
    for it in items:
        if it.get("tipo") != "Story":
            continue
        span = iteration_span(it.get("ciclo"))
        current = span and span[1] <= today <= span[2]
        if it.get("stato story") == "In ciclo" or current:
            stories.append(it)
            if current and header is None:
                header = f"CYCLE {span[0]} {span[1]}..{span[2]}".replace("  ", " ")
    out = [header or "CYCLE current"]
    if not stories:
        return out + ["STORY none in the cycle"]
    for it in stories:
        c = it.get("content") or {}
        n = c.get("number")
        status = it.get("status") or it.get("stato story") or "unknown"
        out.append(f"STORY #{n} «{it.get('title') or c.get('title', '')}» owner={owners(it.get('assignees'))} status={status}")
        for s in subs(c.get("repository") or repo, n):
            on_board = by_number.get(s.get("number")) or {}
            st = on_board.get("stato scope") or on_board.get("status") or s.get("state") or "unknown"
            out.append(f"  SCOPE #{s.get('number')} «{s.get('title', '')}» owner={owners(s.get('assignees'))} status={st}")
    return out


def pending_lines(items: list[dict]) -> list[str]:
    """Stories waiting on a step or on the owner's answer to a proposed change."""
    out = []
    for it in items:
        c = it.get("content") or {}
        labels = [l if isinstance(l, str) else l.get("name", "") for l in it.get("labels") or []]
        head = f"PENDING #{c.get('number')} «{it.get('title') or c.get('title', '')}»"
        if it.get("status") == "Done" or it.get("stato story") in FINISHED:
            continue
        if PROPOSED in labels:
            who = owners(it.get("assignees"))
            out.append(f"{head} next=proposta da approvare from={'owner' if who == 'none' else who}")
            continue
        if it.get("tipo") != "Story":
            continue
        section = PERCORSO.search((c.get("body") or "").replace("\r\n", "\n"))
        step = UNTICKED.search(section.group(1)) if section else None
        if step:
            out.append(f"{head} next={step.group(1)} from={step.group(2) or 'none'}")
    extra = len(out) - MAX_PENDING
    return out[:MAX_PENDING] + ([f"PENDING +{extra} more"] if extra > 0 else [])


def selfcheck() -> int:
    """Offline: the cycle rule on two items, no gh."""
    today = dt.date(2026, 12, 18)
    items = [{"tipo": "Story", "title": "a", "content": {"number": 1}, "ciclo": {"title": "C", "startDate": "2026-12-14", "duration": 14}},
             {"tipo": "Story", "title": "b", "content": {"number": 2}, "stato story": "Fatta"}]
    lines = cycle_lines("o/r", items, lambda r, n: [], today)
    assert lines == ["CYCLE C 2026-12-14..2026-12-27", "STORY #1 «a» owner=none status=unknown"], lines
    assert cycle_lines("o/r", items[1:], lambda r, n: [], today) == ["CYCLE current", "STORY none in the cycle"]
    print("board_cycle selfcheck ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()
    if a.selfcheck:
        return selfcheck()
    root = a.repo_root.resolve()
    try:
        repo, owner, number = board(root)
        names = {f.get("name") for f in gh(root, "project", "field-list", str(number), "--owner", owner,
                                            "--format", "json").get("fields", [])}
        if "Tipo" not in names:
            raise NoBoard("no Tipo/Ciclo fields")
        items = gh(root, "project", "item-list", str(number), "--owner", owner, "--limit", "500",
                   "--format", "json").get("items", [])
        if "Ciclo" not in names:
            lines = ["BOARD none reason=no Tipo/Ciclo fields"]
        else:
            lines = cycle_lines(repo, items, lambda r, n: gh(root, "api", f"repos/{r}/issues/{n}/sub_issues") or [],
                                a.today)
        lines += pending_lines(items)
    except NoBoard as e:
        print(f"BOARD none reason={e}")
        return 0
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
