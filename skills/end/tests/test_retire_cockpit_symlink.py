"""pm_session.py retire-cockpit never deletes through a symlink (review 2026-12-09): a `state/` or a
`current.md` that is a link points somewhere else, which is not the vault's file to remove."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PM_SESSION = Path(__file__).resolve().parents[1] / "scripts" / "pm_session.py"


class Symlink(unittest.TestCase):
    def test_a_symlinked_state_dir_is_refused_and_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault, elsewhere = Path(tmp, "vault"), Path(tmp, "elsewhere")
            vault.mkdir()
            elsewhere.mkdir()
            (vault / "config.yml").write_text("pm: beads\n")
            target = elsewhere / "current.md"
            target.write_text("someone else's file\n")
            os.symlink(elsewhere, vault / "state")
            r = subprocess.run([sys.executable, str(PM_SESSION), "retire-cockpit", "--root", str(vault)],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
