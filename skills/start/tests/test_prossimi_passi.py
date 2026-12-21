"""/start resumes from the PRs: each recent PR's «Prossimo passo» is the session diary (#801).

2026-12-21: 1 of 20 product sessions left a diary; the PR body now carries the next step, so the
brief reads it from GitHub instead of a file nobody wrote.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prossimi_passi as pp  # noqa: E402

APERTO = "## In breve\nx\n## Cosa resta aperto\n- il deploy\n\nProssimo passo: {}\n## Rischio del merge\nx\n"


def github(monkeypatch, prs: list[dict]) -> list:
    """GitHub, the slow boundary: `gh pr list` answers these PRs; the calls are kept."""
    visti = []

    def gh(*args: str) -> str:
        visti.append(args)
        return json.dumps(prs)
    monkeypatch.setattr(pp, "gh", gh)
    return visti


def test_each_recent_pr_shows_its_next_step(monkeypatch, capsys):
    github(monkeypatch, [{"number": 7, "title": "fix: codici bug", "state": "MERGED",
                          "body": APERTO.format("attivare il flag su staging")}])
    assert pp.main(["--days", "3"]) == 0
    out = capsys.readouterr().out
    assert "#7" in out and "attivare il flag su staging" in out


def test_a_pr_that_leaves_nothing_is_not_listed(monkeypatch, capsys):
    github(monkeypatch, [{"number": 8, "title": "docs", "state": "MERGED", "body": APERTO.format("niente")},
                         {"number": 9, "title": "old body", "state": "OPEN", "body": "## In breve\nx\n"}])
    assert pp.main(["--days", "3"]) == 0
    assert "#8" not in capsys.readouterr().out


def test_an_open_pr_without_a_next_step_is_named_so_the_gap_shows(monkeypatch, capsys):
    github(monkeypatch, [{"number": 9, "title": "old body", "state": "OPEN", "body": "## In breve\nx\n"}])
    assert pp.main(["--days", "3"]) == 0
    assert "#9" in capsys.readouterr().out


def test_github_unreachable_says_so_and_never_fails_the_brief(monkeypatch, capsys):
    def rotto(*args: str) -> str:
        raise OSError("gh missing")
    monkeypatch.setattr(pp, "gh", rotto)
    assert pp.main(["--days", "3"]) == 0
    assert "UNKNOWN" in capsys.readouterr().out



def test_an_open_pr_older_than_the_window_still_shows(monkeypatch, capsys):
    """GitHub answers a search with `updated:>=` without the PR last touched ten days ago."""
    vecchia = {"number": 5, "title": "ferma da dieci giorni", "state": "OPEN", "body": APERTO.format("rebase")}

    def gh(*args: str) -> str:
        filtrata = any(a.startswith("updated:") for a in args)
        aperte = "open" in args or not any(a in ("merged", "closed") for a in args)
        return json.dumps([] if filtrata or not aperte else [vecchia])
    monkeypatch.setattr(pp, "gh", gh)
    pp.main(["--days", "3"])
    assert "#5" in capsys.readouterr().out
