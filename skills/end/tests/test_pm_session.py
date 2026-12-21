"""Behaviour tests for end/scripts/pm_session.py on a real bd in a temp dir (ADR 0002: a session log is
a note on the claimed bead, else on that day's session bead for the login; lane-pm phase 4)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SESSION = Path(__file__).resolve().parents[1] / "scripts" / "pm_session.py"
BD = shutil.which("bd")


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)


@unittest.skipUnless(BD, "bd not installed")
class PmSession(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        run(["git", "init", "-q"], self.root)
        run([BD, "init", "--prefix", "t", "-q"], self.root)

    def note(self, text, today, bead=None, repo=None):
        args = [sys.executable, str(SESSION), "note", "--root", str(self.root), "--login", "ann",
                "--text", text, "--today", today] + (["--bead", bead] if bead else []) + (
                ["--repo", repo] if repo else [])
        r = run(args, self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def sessions(self, status="open"):
        rows = json.loads(run([BD, "list", "--label", "kind:session", "--status", status, "--json"],
                              self.root).stdout or "[]")
        return sorted(r["title"] for r in rows)

    def notes(self, bead):
        return json.loads(run([BD, "show", bead, "--json"], self.root).stdout)[0].get("notes", "")

    def test_note_goes_to_claimed_bead(self):
        bead = json.loads(run([BD, "create", "work", "--due", "2026-12-09", "--json"], self.root).stdout)["id"]
        self.assertEqual(self.note("did the thing", "2026-12-01", bead), bead)
        self.assertIn("did the thing", self.notes(bead))
        self.assertEqual(self.sessions(), [])

    def test_note_without_claim_creates_one_session_bead_per_day(self):
        first = self.note("morning", "2026-12-01")
        second = self.note("evening", "2026-12-01")
        self.assertEqual(first, second)
        self.assertEqual(self.sessions(), ["session @ann 2026-12-01"])
        self.assertIn("morning", self.notes(first))
        self.assertIn("evening", self.notes(first))

    def test_next_day_gets_a_new_session_bead(self):
        old = self.note("day one", "2026-12-01")
        new = self.note("day two", "2026-12-02")
        self.assertNotEqual(old, new)
        self.assertEqual(self.sessions(), ["session @ann 2026-12-02"])
        self.assertEqual(self.sessions("closed"), ["session @ann 2026-12-01"])

    def test_a_product_repo_session_gets_its_own_bead_labelled_by_repo(self):
        # founder 2026-12-06: session diaries of product repos go to the company Beads, never the repo.
        vault = self.note("vault work", "2026-12-01")
        prod = self.note("quote fix", "2026-12-01", repo="product-app")
        self.assertNotEqual(vault, prod)
        self.assertEqual(self.sessions(), ["session @ann 2026-12-01", "session @ann 2026-12-01 · product-app"])
        labelled = json.loads(run([BD, "list", "--label", "repo:product-app", "--json"], self.root).stdout)
        self.assertEqual([r["id"] for r in labelled], [prod])

    def test_a_new_day_closes_only_the_same_scope(self):
        self.note("vault", "2026-12-01")
        self.note("prod", "2026-12-01", repo="product-app")
        self.note("prod next", "2026-12-02", repo="product-app")
        self.assertEqual(self.sessions(), ["session @ann 2026-12-01", "session @ann 2026-12-02 · product-app"])

    def test_last_prints_the_newest_note_of_the_repo_session(self):
        self.note("prod morning", "2026-12-01", repo="product-app")
        self.note("vault evening", "2026-12-01")
        r = run([sys.executable, str(SESSION), "last", "--root", str(self.root), "--login", "ann",
                 "--repo", "product-app"], self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("prod morning", r.stdout)
        self.assertNotIn("vault evening", r.stdout)


class SessionHome(unittest.TestCase):
    def test_a_product_repo_beside_a_beads_vault_logs_there_and_a_lone_repo_keeps_its_file(self):
        top = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, top, True)
        (top / "_polaris").mkdir()
        (top / "_polaris" / "config.yml").write_text("pm: beads\n")
        prod = top / "Shop App"
        prod.mkdir()
        run(["git", "init", "-q"], prod)
        run(["git", "remote", "add", "origin", "git@github.com:acme/shop-app.git"], prod)
        r = run([sys.executable, str(SESSION), "home", "--repo-root", str(prod)], prod)
        self.assertEqual(r.stdout.strip(), f"SESSION_HOME=beads vault={(top / '_polaris').resolve()} repo=shop-app")
        (top / "_polaris" / "config.yml").write_text("pm: markdown\n")
        r = run([sys.executable, str(SESSION), "home", "--repo-root", str(prod)], prod)
        self.assertEqual(r.stdout.strip(), "SESSION_HOME=file")


if __name__ == "__main__":
    unittest.main()
