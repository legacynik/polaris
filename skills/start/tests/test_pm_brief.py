"""Behaviour tests for start/scripts/pm_brief.py: the Beads-mode brief puts what waits on the founder
first, never prints an empty brief when the view fails (ADR 0002, lane-pm phase 4), and shows the
next step of the newest checkpoint (phase 5A)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BRIEF = Path(__file__).resolve().parents[1] / "scripts" / "pm_brief.py"
VAULT = Path(__file__).resolve().parents[3]
FIXTURES = VAULT / "scripts" / "fixtures" / "pm_view"


def brief(fixture: str):
    return subprocess.run([sys.executable, str(BRIEF), "--root", str(VAULT), "--login", "ann",
                           "--fixtures", str(FIXTURES / fixture), "--now", "2026-12-01T12:00:00Z"],
                          capture_output=True, text=True, timeout=120)


class PmBrief(unittest.TestCase):
    def test_brief_caps_and_orders_lanes_without_dumping_the_cockpit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            lanes = [
                {"id": "l-due", "status": "open", "repo": "vault", "lane": "due",
                 "due": "2026-12-03", "branch": "main", "prs": [], "next": "third"},
                {"id": "l-old", "status": "open", "repo": "app", "lane": "old",
                 "due": "2026-11-20", "branch": "fix/old", "prs": ["#2"], "next": "second"},
                {"id": "l-run", "status": "in_progress", "repo": "app", "lane": "run",
                 "due": "2026-12-04", "branch": "feat/run", "prs": ["#1"], "next": "first"},
            ] + [{"id": f"l-{n:02}", "status": "open", "repo": "vault", "lane": f"later-{n}",
                  "due": f"2026-12-{n + 4:02}", "branch": "main", "prs": [], "next": "later"}
                 for n in range(10)]
            doc = {"generated_at": "2026-12-01T12:00:00Z", "waiting_on_founder": [],
                   "overdue": [], "top": [], "lanes": lanes, "full_cockpit_marker": "must stay hidden"}
            (root / "scripts" / "pm_view.py").write_text(
                "import json, sys\nfrom pathlib import Path\n"
                f"Path(sys.argv[sys.argv.index('--out') + 1]).write_text({json.dumps(json.dumps(doc))})\n")
            r = subprocess.run([sys.executable, str(BRIEF), "--root", tmp, "--login", "ann",
                                "--fixtures", tmp], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        shown = [line for line in r.stdout.splitlines() if line.startswith("LANE ")]
        self.assertEqual(len(shown), 10)
        self.assertIn("l-run in_progress app/run", shown[0])
        self.assertIn("l-old open app/old", shown[1])
        self.assertIn("l-due open vault/due", shown[2])
        self.assertIn("branch feat/run", shown[0])
        self.assertIn("PRs #1", shown[0])
        self.assertIn("next first", shown[0])
        self.assertIn("LANES_REST 3", r.stdout)
        self.assertNotIn("must stay hidden", r.stdout)

    def test_brief_lists_waiting_first(self):
        r = brief("founder")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertTrue(lines[0].startswith("WAITING 3"), lines)
        self.assertIn("f-ask", lines[1])
        self.assertTrue(any(line.startswith("TOP f-goal") for line in lines), lines)

    def test_brief_reports_view_error(self):
        r = brief("unreachable")
        self.assertEqual(r.returncode, 1)
        self.assertTrue(r.stdout.startswith("PM_ERROR "), r.stdout)
        self.assertNotIn("WAITING", r.stdout)

    @unittest.skipUnless(shutil.which("bd"), "bd (Beads) not installed")
    def test_brief_shows_the_newest_checkpoint_next_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args):
                r = subprocess.run(args, cwd=tmp, capture_output=True, text=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                return r.stdout

            # The real view needs GitHub: this one is empty, the Beads side is real.
            (Path(tmp) / "scripts").mkdir()
            (Path(tmp) / "scripts" / "pm_view.py").write_text(
                "import json, sys\nfrom pathlib import Path\n"
                "Path(sys.argv[sys.argv.index('--out') + 1]).write_text(json.dumps("
                "{'waiting_on_founder': [], 'overdue': [], 'top': []}))\n")
            run("git", "init", "-q")
            run("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
                "--no-verify", "--allow-empty", "-m", "first")
            run("bd", "init", "--prefix", "t", "-q")
            out = run("bd", "create", "work", "--due", "2026-12-31", "--json")
            bead = json.loads(out[out.index("{"):])["id"]
            live = (sys.executable, str(BRIEF), "--root", tmp, "--login", "ann")
            self.assertNotIn("NEXT", run(*live))
            for step in ("old step", "open the PR"):
                run(sys.executable, str(VAULT / "scripts" / "pm.py"), "checkpoint", "--bead", bead,
                    "--event", "left-midway", "--doing", "followed",
                    "--next", step, "--repo", tmp)
            shown = [line for line in run(*live).splitlines() if line.startswith("NEXT")]
            self.assertEqual(len(shown), 1, shown)
            self.assertIn(bead, shown[0])
            self.assertTrue(shown[0].endswith("open the PR"), shown)


if __name__ == "__main__":
    unittest.main()


class GitMorningLine(unittest.TestCase):
    """The nightly main alignment (hooks/main_align.py) leaves one summary line; /start shows it."""

    def run_with(self, summary: str | None, now: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            if summary is not None:
                Path(tmp, "summary.txt").write_text(summary + "\n")
            env = {**__import__("os").environ, "POLARIS_ALIGN_HOME": tmp}
            r = subprocess.run([sys.executable, str(BRIEF), "--root", str(VAULT), "--login", "ann",
                                "--fixtures", str(FIXTURES / "founder"), "--now", now],
                               capture_output=True, text=True, timeout=120, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            return [line for line in r.stdout.splitlines() if line.startswith("GIT")]

    def test_last_nights_summary_is_one_git_line(self):
        line = "2026-12-16T04:30Z git mains: aligned 3, archived 1 (Acme App), skipped 0"
        self.assertEqual(self.run_with(line, "2026-12-16T09:00:00Z"), [f"GIT {line}"])

    def test_a_summary_older_than_a_day_and_a_half_is_called_stale(self):
        line = "2026-12-10T04:30Z git mains: aligned 4, archived 0, skipped 0"
        got = self.run_with(line, "2026-12-16T09:00:00Z")
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0].startswith("GIT STALE"), got)

    def test_no_summary_says_the_job_has_not_run(self):
        got = self.run_with(None, "2026-12-16T09:00:00Z")
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0].startswith("GIT UNKNOWN"), got)
