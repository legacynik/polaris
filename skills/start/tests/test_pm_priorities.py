"""Behaviour tests for start/scripts/pm_priorities.py: the priorities are computed when asked, from
the live sources (lane-pm plan, 5B.live, founder 2026-12-09), never read from a stored file.
Each line names its source id and why it is there; a source that fails is named, never an empty list."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pm_priorities.py"
VAULT = Path(__file__).resolve().parents[3]
FOUNDER = VAULT / "scripts" / "fixtures" / "pm_view" / "founder"
NOW = "2026-12-01T12:00:00Z"
RED_PR = {"number": 77, "title": "fix(x): y", "statusCheckRollup": [
    {"name": "test", "conclusion": "FAILURE"}, {"name": "lint", "conclusion": "SUCCESS"}]}
GREEN_PR = {"number": 78, "title": "feat: z", "statusCheckRollup": [{"name": "test", "conclusion": "SUCCESS"}]}


def fixtures(tmp: str, broken=(), extra_beads=0) -> str:
    d = Path(tmp, "fx")
    shutil.copytree(FOUNDER, d)
    (d / "ci.json").write_text(json.dumps([RED_PR, GREEN_PR]))
    with (d / "beads.jsonl").open("a") as fh:
        for n in range(extra_beads):
            fh.write(json.dumps({"_type": "issue", "id": f"r-{n:02d}", "title": f"ready {n}",
                                 "status": "open", "priority": 2, "issue_type": "task",
                                 "created_at": "2026-11-20T10:00:00Z", "due_at": "2026-12-20T10:00:00Z",
                                 "labels": []}) + "\n")
    for name in broken:
        (d / name).write_text("{not json" if name.endswith(".json") else "")
    return str(d)


def run(fx: str):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(VAULT), "--fixtures", fx, "--now", NOW],
                          capture_output=True, text=True, timeout=120)


def ranked(stdout: str) -> list:
    return [ln for ln in stdout.splitlines() if ln[:1].isdigit()]


class Priorities(unittest.TestCase):
    def test_priorities_rank_founder_first_with_why_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(fixtures(tmp))
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = ranked(r.stdout)
        self.assertTrue(lines[0].startswith("1. f-ask "), lines)
        self.assertIn("waiting on you since 2026-11-20", lines[0])
        self.assertIn("[beads]", lines[0])
        pr = [ln for ln in lines if "#2874" in ln]
        self.assertTrue(pr and "[github]" in pr[0], lines)
        red = [ln for ln in lines if "#77" in ln]
        self.assertTrue(red and "CI red: test" in red[0], lines)
        self.assertFalse(any("#78" in ln for ln in lines), lines)
        self.assertNotIn("UNKNOWN beads", r.stdout)

    def test_priorities_cap_at_seven(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(fixtures(tmp, extra_beads=12))
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = ranked(r.stdout)
        self.assertEqual(len(lines), 7, r.stdout)
        self.assertEqual([ln.split(".")[0] for ln in lines], [str(n) for n in range(1, 8)])

    def test_priorities_unknown_source_is_named_not_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(fixtures(tmp, broken=("goals.json", "prs.json", "ci.json")))
        self.assertEqual(r.returncode, 0, r.stderr)
        for source in ("goals", "prs", "ci"):
            self.assertIn(f"UNKNOWN {source}", r.stdout)
        self.assertTrue(ranked(r.stdout)[0].startswith("1. f-ask "), r.stdout)

    def test_priorities_every_source_down_exits_one_without_a_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(fixtures(tmp, broken=("beads.jsonl", "goals.json", "prs.json", "ci.json")))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(ranked(r.stdout), [])
        self.assertIn("UNKNOWN beads", r.stdout)

    def test_local_ci_notice_names_the_tracker_repo_from_config(self):
        """The «CI runs locally» line names the repo the vault's config.yml declares, never a baked-in one."""
        repo = re.search(r"^\s*github_repo:\s*(\S+)", (VAULT / "config.yml").read_text(), re.M).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            r = run(fixtures(tmp))
        self.assertIn(f"UNKNOWN ci {repo}: Actions disabled, CI runs locally", r.stdout)

    def test_local_ci_notice_reads_the_repo_from_the_given_config(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import pm_priorities
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "config.yml").write_text("tracker:\n  github_repo: example-org/vault\n")
            self.assertEqual(pm_priorities.local_ci(Path(tmp)),
                             "UNKNOWN ci example-org/vault: Actions disabled, CI runs locally (scripts/ci_local.py)")
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(pm_priorities.local_ci(Path(tmp)),
                             "UNKNOWN ci: Actions disabled, CI runs locally (scripts/ci_local.py)")


if __name__ == "__main__":
    unittest.main()
