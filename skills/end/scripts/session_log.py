#!/usr/bin/env python3
"""session_log.py — the session diary's file name, one file per session (owner 2026-12-21).

Parallel panels of one login used to append to the same `team/<login>/sessions/YYYY-MM-DD-@<login>.md`
and conflict. A session now owns `YYYY-MM-DD-HHMM-<sid8>.md` (sid8 = the first eight characters of the
session id), named when it first writes and kept for the whole session, across midnight too. Without a
session id (a harness that exports none) the old daily name stays, so nothing that wrote it breaks.

    session_log.py path   --dir <sessions dir> --login <login> [--sid <session id>]
    session_log.py list   --dir <sessions dir>      every diary, newest first, both shapes
    session_log.py newest --dir <sessions dir>      the first of `list`, or nothing
    session_log.py --selfcheck

Newest first: by date, then by the HHMM in the name; a daily file has none, so its last write time
stands in. `SESSION_LOG_NOW` (ISO) pins the clock for tests. Stdlib only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

NEW = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d{4})-([0-9A-Za-z]{1,8})\.md$")
DAILY = re.compile(r"^(\d{4}-\d{2}-\d{2})-@[A-Za-z0-9-]+\.md$")


def _now() -> datetime:
    fixed = os.environ.get("SESSION_LOG_NOW")
    return datetime.fromisoformat(fixed) if fixed else datetime.now()


def sid8(sid: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", sid or "")[:8]


def _key(path: Path) -> tuple[str, str, str] | None:
    m = NEW.match(path.name)
    if m:
        return m.group(1), m.group(2), path.name
    m = DAILY.match(path.name)
    if m:
        try:
            hhmm = datetime.fromtimestamp(path.stat().st_mtime).strftime("%H%M")
        except OSError:
            hhmm = "0000"
        return m.group(1), hhmm, path.name
    return None


def ordered(directory: Path) -> list[Path]:
    """Every diary file in the directory, newest first; other files are not diaries."""
    if not directory.is_dir():
        return []
    keyed = [(k, p) for p in directory.iterdir() if p.is_file() and (k := _key(p))]
    return [p for _, p in sorted(keyed, key=lambda kp: kp[0], reverse=True)]


def path_for(directory: Path, login: str, sid: str = "", now: datetime | None = None) -> Path:
    """This session's diary: the file already named for its id, else a new name; no id, the daily file."""
    now = now or _now()
    short = sid8(sid)
    if not short:
        return directory / f"{now:%Y-%m-%d}-@{login}.md"
    mine = [p for p in ordered(directory) if (m := NEW.match(p.name)) and m.group(3) == short]
    return mine[0] if mine else directory / f"{now:%Y-%m-%d-%H%M}-{short}.md"


def selfcheck() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        folder, now = Path(d), datetime(2026, 12, 21, 14, 30)
        new = path_for(folder, "ada", "abcdef12-x", now)
        new.write_text("x")
        ok = [new.name == "2026-12-21-1430-abcdef12.md",
              path_for(folder, "ada", "abcdef12-x", datetime(2026, 12, 22, 9, 0)) == new,
              path_for(folder, "ada", "", now).name == "2026-12-21-@ada.md",
              ordered(folder) == [new]]
    print(f"session_log selfcheck: {'ok' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
    return 0 if all(ok) else 1


def main(argv: list[str] | None = None) -> int:
    if (argv if argv is not None else sys.argv[1:]) == ["--selfcheck"]:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("path", "list", "newest"):
        p = sub.add_parser(name)
        p.add_argument("--dir", required=True, type=Path)
        if name == "path":
            p.add_argument("--login", required=True)
            p.add_argument("--sid", default="")
    a = ap.parse_args(argv)
    if a.cmd == "path":
        print(path_for(a.dir, a.login, a.sid))
    elif a.cmd == "list":
        for p in ordered(a.dir):
            print(p)
    else:
        found = ordered(a.dir)
        if found:
            print(found[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
