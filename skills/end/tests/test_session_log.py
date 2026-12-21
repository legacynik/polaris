"""One diary file per session (owner 2026-12-21): parallel panels never write the same file.

The writer names `YYYY-MM-DD-HHMM-<sid8>.md` and keeps that name for the whole session; with no
session id it keeps the old daily `YYYY-MM-DD-@<login>.md`. Readers take both shapes, newest first.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "session_log.py"


def run(*args: str) -> str:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          check=True, env={**os.environ, "SESSION_LOG_NOW": "2026-12-21T14:30"}).stdout.strip()


def test_a_session_gets_its_own_file_and_keeps_it(tmp_path):
    first = run("path", "--dir", str(tmp_path), "--login", "ada", "--sid", "abcdef12-3456-7890")
    assert first == str(tmp_path / "2026-12-21-1430-abcdef12.md")
    Path(first).write_text("## 14:30 — one\n")
    other = run("path", "--dir", str(tmp_path), "--login", "ada", "--sid", "99999999-0000")
    assert other == str(tmp_path / "2026-12-21-1430-99999999.md")
    (tmp_path / "2026-12-21-1430-abcdef12.md").touch()
    again = subprocess.run([sys.executable, str(SCRIPT), "path", "--dir", str(tmp_path), "--login", "ada",
                            "--sid", "abcdef12-3456-7890"], capture_output=True, text=True, check=True,
                           env={**os.environ, "SESSION_LOG_NOW": "2026-12-21T17:05"}).stdout.strip()
    assert again == first


def test_no_session_id_keeps_the_daily_file(tmp_path):
    assert run("path", "--dir", str(tmp_path), "--login", "ada", "--sid", "") == \
        str(tmp_path / "2026-12-21-@ada.md")


def test_newest_first_across_both_shapes(tmp_path):
    names = ["2026-12-20-@ada.md", "2026-12-21-0900-aaaaaaaa.md", "2026-12-21-1600-bbbbbbbb.md",
             "2026-12-21-@ada.md", "notes.txt"]
    for n in names:
        (tmp_path / n).write_text("x")
    legacy = tmp_path / "2026-12-21-@ada.md"  # last written at 12:00: between the two new files
    stamp = datetime(2026, 12, 21, 12, 0).timestamp()
    os.utime(legacy, (stamp, stamp))
    assert run("list", "--dir", str(tmp_path)).splitlines() == [
        str(tmp_path / n) for n in ("2026-12-21-1600-bbbbbbbb.md", "2026-12-21-@ada.md",
                                    "2026-12-21-0900-aaaaaaaa.md", "2026-12-20-@ada.md")]
    assert run("newest", "--dir", str(tmp_path)) == str(tmp_path / "2026-12-21-1600-bbbbbbbb.md")
