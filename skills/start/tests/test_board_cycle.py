"""Behaviour tests for start/scripts/board_cycle.py: a repo whose board has Tipo and Ciclo prints the
current cycle — stories In ciclo, their scopes (sub-issues), assignee and status; a board without
those fields, or no board, prints one `BOARD none` line and exits 0 so start keeps its older view.
`gh` is an external fake on PATH that answers from fixtures."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "board_cycle.py"

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
fx = json.load(open(os.environ["FAKE_GH_FIXTURES"]))
if a[:2] == ["repo", "view"]:
    print(json.dumps(fx["repo"]))
elif a[:2] == ["project", "field-list"]:
    print(json.dumps(fx["fields"]))
elif a[:2] == ["project", "item-list"]:
    print(json.dumps(fx["items"]))
elif a[0] == "api":
    print(json.dumps(fx["subs"].get(a[1], [])))
else:
    sys.exit(2)
'''

REPO = {"nameWithOwner": "acme/app", "owner": {"login": "acme"},
        "projectsV2": {"Nodes": [{"number": 1, "title": "Board"}]}}
FIELDS = {"fields": [{"name": "Tipo", "type": "ProjectV2SingleSelectField"},
                     {"name": "Stato story", "type": "ProjectV2SingleSelectField"},
                     {"name": "Ciclo", "type": "ProjectV2IterationField"}]}


def item(n, title, tipo, assignees=(), **fields):
    return {"title": title, "tipo": tipo, "assignees": list(assignees),
            "content": {"number": n, "repository": "acme/app", "type": "Issue"}, **fields}


ITEMS = {"items": [
    item(12, "Export the document with my logo", "Story", ["ann"], **{"stato story": "In ciclo",
         "status": "In Progress", "ciclo": {"title": "Cycle 3", "startDate": "2026-12-14", "duration": 14}}),
    item(15, "Logo upload", "Scope", ["bob"], **{"stato scope": "In corso"}),
    item(20, "An alert before a deadline", "Story", [], **{"stato story": "Fatta"}),
]}
SUBS = {"repos/acme/app/issues/12/sub_issues": [
    {"number": 15, "title": "Logo upload", "state": "open", "assignees": [{"login": "bob"}]},
    {"number": 16, "title": "Logo in the PDF", "state": "closed", "assignees": []}]}


class BoardCycle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "bin").mkdir()
        gh = self.tmp / "bin" / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)

    def run_with(self, repo=REPO, fields=FIELDS, items=ITEMS, subs=SUBS) -> subprocess.CompletedProcess:
        fx = self.tmp / "fx.json"
        fx.write_text(json.dumps({"repo": repo, "fields": fields, "items": items, "subs": subs}))
        env = {**os.environ, "PATH": f"{self.tmp / 'bin'}{os.pathsep}{os.environ['PATH']}",
               "FAKE_GH_FIXTURES": str(fx)}
        return subprocess.run([sys.executable, str(SCRIPT), "--repo-root", str(self.tmp), "--today", "2026-12-18"],
                              capture_output=True, text=True, env=env, timeout=60, cwd=self.tmp)

    def test_cycle_lists_stories_in_cycle_with_scopes_owner_and_status(self):
        r = self.run_with()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "CYCLE Cycle 3 2026-12-14..2026-12-27",
            "STORY #12 «Export the document with my logo» owner=@ann status=In Progress",
            "  SCOPE #15 «Logo upload» owner=@bob status=In corso",
            "  SCOPE #16 «Logo in the PDF» owner=none status=closed",
        ])

    def test_board_without_cycle_fields_prints_board_none(self):
        fields = {"fields": [f for f in FIELDS["fields"] if f["name"] != "Ciclo"]}
        r = self.run_with(fields=fields)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "BOARD none reason=no Tipo/Ciclo fields"))

    def test_repo_without_board_prints_board_none(self):
        r = self.run_with(repo={**REPO, "projectsV2": {"Nodes": []}})
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "BOARD none reason=no board linked"))

    def test_open_stories_with_an_unticked_percorso_step_print_what_waits_on_whom(self):
        body = ("Come …\n\n## Percorso\n- [x] scritta\n- [x] peso confermato\n"
                "- [ ] punti approvati — attende @ann (punti 2, 4)\n- [ ] pronta\n\n## Registro\n- x\n")
        done = "## Percorso\n- [x] scritta\n- [x] rilasciata\n"
        items = {"items": ITEMS["items"] + [
            item(30, "Share the quote by link", "Story"),
            item(31, "Old story", "Story"), item(32, "Shipped", "Story")]}
        items["items"][-3]["content"]["body"] = body.replace("\n", "\r\n")
        items["items"][-1]["content"]["body"] = done
        items["items"].append(item(33, "Released", "Story", status="Done"))
        items["items"][-1]["content"]["body"] = body
        items["items"].append(item(34, "Fatta in prod", "Story", **{"stato story": "Fatta"}))
        items["items"][-1]["content"]["body"] = body
        r = self.run_with(items=items)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([l for l in r.stdout.splitlines() if l.startswith("PENDING")],
                         ["PENDING #30 «Share the quote by link» next=punti approvati from=@ann (punti 2, 4)"])

    def test_a_proposed_change_waits_on_the_story_owner(self):
        items = {"items": [item(40, "Export with logo", "Story", ["ann"], labels=["story", "story-proposta"])]}
        r = self.run_with(items=items)
        self.assertIn("PENDING #40 «Export with logo» next=proposta da approvare from=@ann", r.stdout.splitlines())

    def test_board_without_a_cycle_still_lists_what_is_pending(self):
        fields = {"fields": [f for f in FIELDS["fields"] if f["name"] != "Ciclo"]}
        items = {"items": [item(40, "Export with logo", "Story", [], labels=["story-proposta"])]}
        r = self.run_with(fields=fields, items=items)
        self.assertEqual(r.stdout.splitlines(), ["BOARD none reason=no Tipo/Ciclo fields",
                                                 "PENDING #40 «Export with logo» next=proposta da approvare from=owner"])


if __name__ == "__main__":
    unittest.main()
