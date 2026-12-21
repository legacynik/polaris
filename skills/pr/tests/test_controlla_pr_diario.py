"""The PR body is the session diary (the vault repo's #801).

2026-12-21: on the product repository 1 of 20 sessions since 2026-12-19 left a diary entry, because
the diary depended on `/end` and nobody ran it. Owner: «Apri la PR, il diario si scrive da solo».
The checker that already gates `gh pr create` now refuses a body that does not say what is left
open and the next step.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import controlla_pr as cp  # noqa: E402

TESTA = "## In breve\nx\n\nNessuna issue.\n\n## Cosa cambia\nx\n"


def test_a_body_without_what_is_left_open_and_the_next_step_is_refused_and_told_what_to_write():
    errori = cp.controlla(TESTA + "## Rischio del merge\nbasso\n", {}, None)
    assert any("Cosa resta aperto" in e and "Prossimo passo:" in e for e in errori)


def test_an_open_section_without_the_next_step_line_is_refused():
    corpo = TESTA + "## Cosa resta aperto\n- il deploy\n## Rischio del merge\nbasso\n"
    assert any("Prossimo passo:" in e for e in cp.controlla(corpo, {}, None))


def test_a_body_with_the_open_section_and_its_next_step_passes():
    corpo = TESTA + "## Cosa resta aperto\n- il deploy\n\nProssimo passo: deploy dopo il merge\n## Rischio del merge\nbasso\n"
    assert cp.controlla(corpo, {}, None) == []


def test_work_that_leaves_nothing_open_passes_with_niente():
    corpo = TESTA + "## Still open\nnothing\n\n**Next step:** none\n## Merge risk\nlow\n"
    assert cp.controlla(corpo, {}, None) == []
