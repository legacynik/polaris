"""checkpoint.sh verify in Beads mode reads only this login's session note (5B.live, 2026-12-09):
another panel's note with the same title is not this session's checkpoint.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_beads_scope.py
"""
from __future__ import annotations

import shutil
import sys

import pytest

from test_checkpoint_beads_mode import END, _run, _verify, vault  # noqa: F401 — the fixture

pytestmark = pytest.mark.skipif(not shutil.which("bd"), reason="bd (Beads) not installed")


def note(vault, login: str, text: str) -> None:
    _run(vault, sys.executable, str(END / "pm_session.py"), "note", "--root", str(vault), "--login", login,
         "--text", text)


def test_another_logins_note_does_not_verify(vault):
    note(vault, "someone-else", "shared title — Done: x")
    r = _verify(vault, "shared title")
    assert r.returncode == 1, r.stdout
    assert "no session note" in r.stdout


def test_prepare_in_the_vault_retires_the_stale_cockpit(vault):
    cockpit = vault / "state" / "current.md"
    cockpit.parent.mkdir()
    cockpit.write_text("Updated: 2026-11-11\n## Active Priorities\n1. old\n")
    r = _run(vault, "bash", str(END / "checkpoint.sh"), "prepare")
    assert "COCKPIT=retired" in r.stdout
    assert not cockpit.exists()
