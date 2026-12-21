"""A bug's PR needs its «Diagnosi» (bugfix step 1) on the issue.

2026-12-21: on the product repository 0 of the 25 most recent closed `bug` issues carried a «Diagnosi»
comment; the 2026-12-19 fixes that went in badly skipped it. The checker that gates `gh pr create`
refuses a PR touching a `bug` issue whose comments hold no «Diagnosi».
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import controlla_pr as cp  # noqa: E402
import rete_pr  # noqa: E402

CORPO = ("## In breve\nCambia x.\n\nCloses #1\n"
         "## Criteri delle issue\n### #1 t\n| # | Criterio | Esito | Prova |\n|---|---|---|---|\n| 1 | a | ✅ | log |\n"
         "## Cosa cambia\nx\n## Decisioni\nx\n## Prove\ntest verdi\n"
         "## Cosa resta aperto\nniente\nProssimo passo: niente\n## Rischio del merge\nx\n")


def github(monkeypatch, labels: list[str], comments: list[str], created: str = "2026-12-22T09:00:00Z") -> None:
    """GitHub, the slow boundary: issue #1 with these labels and comments."""
    def gh(*args: str) -> str:
        if args[:2] == ("issue", "view"):
            return json.dumps({"body": "## Acceptance criteria\n- [ ] a\n", "url": "https://github.com/o/r/issues/1",
                               "labels": [{"name": n} for n in labels], "comments": [{"body": c} for c in comments]})
        return json.dumps({"files": [{"path": "api/app.py"}], "headRefOid": "a" * 40, "body": CORPO,
                           "closingIssuesReferences": [{"number": 1}], "createdAt": created})
    monkeypatch.setattr(rete_pr, "gh", gh)


def judge(tmp_path, monkeypatch) -> int:
    f = tmp_path / "body.md"
    f.write_text(CORPO, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["controlla_pr.py", "--body", str(f), "--no-visuale", "-R", "o/r"])
    return cp.main()


def test_a_pr_closing_a_bug_without_its_diagnosi_is_refused(tmp_path, monkeypatch, capsys):
    github(monkeypatch, ["bug"], ["Riproduco su staging."])
    assert judge(tmp_path, monkeypatch) == 1
    out = capsys.readouterr().out
    assert "#1" in out and "Diagnosi" in out


def test_a_pr_closing_a_bug_with_its_diagnosi_passes(tmp_path, monkeypatch, capsys):
    github(monkeypatch, ["bug"], ["Riproduco su staging.", "## Diagnosi\n\nCausa: x. A: patch. B: owner unico."])
    assert judge(tmp_path, monkeypatch) == 0


def test_a_pr_closing_a_feature_needs_no_diagnosi(tmp_path, monkeypatch, capsys):
    github(monkeypatch, ["enhancement"], [])
    assert judge(tmp_path, monkeypatch) == 0


def test_a_pr_opened_before_the_rule_is_not_refused_for_a_missing_diagnosi(tmp_path, monkeypatch, capsys):
    github(monkeypatch, ["bug"], ["Riproduco su staging."], created="2026-12-01T09:00:00Z")
    f = tmp_path / "body.md"
    f.write_text(CORPO, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["controlla_pr.py", "--body", str(f), "--pr", "7", "--no-visuale", "-R", "o/r"])
    assert cp.main() == 0
