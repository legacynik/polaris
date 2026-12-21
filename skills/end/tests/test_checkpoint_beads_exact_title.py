"""checkpoint.sh verify in Beads mode matches the checkpoint title exactly (round 3, 2026-12-09):
a title that is only part of an earlier note's title, or a word after it, is not this checkpoint.
The title is what precedes ` — ` in the note, after an optional `session end · `.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_beads_exact_title.py
"""
from __future__ import annotations

import shutil
import sys

import pytest

from test_checkpoint_beads_mode import END, _run, _verify, vault  # noqa: F401 — the fixture

pytestmark = pytest.mark.skipif(not shutil.which("bd"), reason="bd (Beads) not installed")


def note(vault, text: str) -> None:
    _run(vault, sys.executable, str(END / "pm_session.py"), "note", "--root", str(vault), "--login", "probe",
         "--text", text)


def test_part_of_an_earlier_title_does_not_verify(vault):
    note(vault, "T5 — Done: x · Next: none")
    assert _verify(vault, "T").returncode == 1
    assert _verify(vault, "Done").returncode == 1
    assert _verify(vault, "T5").returncode == 0


def test_a_close_title_matches_after_its_prefix(vault):
    note(vault, "session end · pricing lane — Done: #12 merged")
    assert _verify(vault, "pricing").returncode == 1
    assert _verify(vault, "pricing lane").returncode == 0
