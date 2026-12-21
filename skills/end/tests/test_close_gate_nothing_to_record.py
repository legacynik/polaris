"""checkpoint.sh close-gate — the close needs no diary when the session has nothing to record.

A session that wrote its result to its bead and owes no harvest closes with «nothing to record»
(owner 2026-12-15, after b3020d44 was blocked on 15/12); a harvest still owed refuses the close.

    python3 -m pytest skills-suite/end/tests/test_close_gate_nothing_to_record.py
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_close_gates import TODAY, _repo, _run, _scratch  # noqa: E402


def test_no_diary_and_no_harvest_owed_closes_with_nothing_to_record(tmp_path):
    rc, out = _run(_repo(tmp_path), "close-gate")
    assert rc == 0, out
    assert "nothing to record" in out, out


def test_a_harvest_owed_still_refuses_the_close(tmp_path):
    repo = _repo(tmp_path)
    _scratch(repo, "the founder: never do X again\n")
    rc, out = _run(repo, "close-gate")
    assert rc == 1 and "CLOSE_GATE=refused" in out, out


def test_a_diary_written_today_closes_naming_it(tmp_path):
    repo = _repo(tmp_path)
    diary = repo / "_polaris" / "team" / "probe" / "sessions" / f"{TODAY}-@probe.md"
    diary.parent.mkdir(parents=True)
    diary.write_text("# session\n")
    rc, out = _run(repo, "close-gate")
    assert rc == 0 and diary.name in out and "nothing to record" not in out, out


def _diary(repo: Path, day: str) -> Path:
    diary = repo / "_polaris" / "team" / "probe" / "sessions" / f"{day}-@probe.md"
    diary.parent.mkdir(parents=True, exist_ok=True)
    diary.write_text("# session\n")
    return diary


def test_a_diary_that_cannot_be_read_refuses_the_close(tmp_path):
    if os.geteuid() == 0:
        return
    diary = _diary(_repo(tmp_path), TODAY)
    diary.chmod(0)
    try:
        rc, out = _run(tmp_path.resolve(), "close-gate")
    finally:
        diary.chmod(0o644)
    assert rc == 1 and "CLOSE_GATE=refused" in out and "nothing to record" not in out, out


def test_a_session_that_crossed_midnight_closes_naming_yesterdays_diary(tmp_path):
    diary = _diary(_repo(tmp_path), f"{date.today() - timedelta(days=1):%Y-%m-%d}")
    rc, out = _run(tmp_path.resolve(), "close-gate")
    assert rc == 0 and diary.name in out and "nothing to record" not in out, out


def test_a_diary_path_that_is_not_a_readable_file_refuses_the_close(tmp_path):
    for i, make in enumerate((lambda p: p.mkdir(), lambda p: p.symlink_to(tmp_path / "gone"))):
        (tmp_path / str(i)).mkdir()
        repo = _repo(tmp_path / str(i))
        diary = repo / "_polaris" / "team" / "probe" / "sessions" / f"{TODAY}-@probe.md"
        diary.parent.mkdir(parents=True)
        make(diary)
        rc, out = _run(repo, "close-gate")
        assert rc == 1 and "CLOSE_GATE=refused" in out, out
