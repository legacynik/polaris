"""Behaviour tests for start/scripts/pm_mode.py: Beads mode only in the vault (marker `pm: beads` in
config.yml) with a working bd; everywhere else Markdown mode, with the reason; the vault with a broken bd fails closed (ADR 0002, lane-pm phase 4)."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MODE = Path(__file__).resolve().parents[1] / "scripts" / "pm_mode.py"
BD = shutil.which("bd")


def mode(root: Path, env=None) -> str:
    r = subprocess.run([sys.executable, str(MODE), "--root", str(root)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class PmMode(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        subprocess.run(["git", "init", "-q"], cwd=self.root)

    def marker(self):
        (self.root / "config.yml").write_text("tracker:\n  github_repo: x/y\npm: beads\n")

    @unittest.skipUnless(BD, "bd not installed")
    def test_mode_beads_with_marker_and_bd(self):
        self.marker()
        subprocess.run([BD, "init", "--prefix", "t", "-q"], cwd=self.root, capture_output=True, timeout=120)
        self.assertEqual(mode(self.root), "PM_MODE=beads")

    def test_mode_markdown_without_marker(self):
        (self.root / "config.yml").write_text("tracker:\n  github_repo: x/y\n")
        self.assertEqual(mode(self.root), "PM_MODE=markdown reason=no marker")

    # bd missing with the marker set: test_pm_mode_fail_closed.py (fails closed, never Markdown).


if __name__ == "__main__":
    unittest.main()
