"""checkpoint.sh verify in Beads mode accepts only this login's session note of today, for this scope
(review 2026-12-09): a note on any other bead touched today that happens to carry the title is not it.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_beads_foreign.py
"""
from __future__ import annotations

import json
import shutil

import pytest

from test_checkpoint_beads_mode import _run, _verify, vault  # noqa: F401 — the fixture

pytestmark = pytest.mark.skipif(not shutil.which("bd"), reason="bd (Beads) not installed")


def test_a_note_on_another_bead_does_not_verify(vault):
    out = _run(vault, "bd", "create", "someone's work", "--json").stdout
    bead = json.loads(out[out.index("{"):])["id"]
    _run(vault, "bd", "note", bead, "colleague: live priorities reviewed")
    r = _verify(vault, "live priorities")
    assert r.returncode == 1, r.stdout
    assert "no session note" in r.stdout
