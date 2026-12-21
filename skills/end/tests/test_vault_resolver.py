"""The vault resolver (decision 2026-12-20): pm_session.py resolves the Beads vault as
POLARIS_VAULT, then the main checkout of this repo when it holds a Beads database, then the one-line
`~/.polaris/vault`, else refuses. A clone of the vault without a database (the old second copy
~/.polaris-skills) never becomes the write target, and the lane lock lands in the vault's .beads."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SESSION = Path(__file__).resolve().parents[1] / "scripts" / "pm_session.py"
BD = shutil.which("bd")


def run(args, cwd, env=None):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120, env=env)


def git_repo(path: Path, marker: bool, formulas: bool = False) -> None:
    path.mkdir(parents=True)
    if formulas:  # the vault repo tracks .beads/formulas: every clone and worktree has a .beads dir
        (path / ".beads" / "formulas").mkdir(parents=True)
        (path / ".beads" / "formulas" / "x.toml").write_text("x = 1\n")
    run(["git", "init", "-q", "-b", "main"], path)
    if marker:
        (path / "config.yml").write_text("pm: beads\n")
    (path / "f").write_text("x\n")
    run(["git", "add", "-A"], path)
    run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], path)


@unittest.skipUnless(BD, "bd not installed")
class VaultResolver(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vault = self.tmp / "vault"
        git_repo(self.vault, marker=True)
        run([BD, "init", "--prefix", "v", "-q"], self.vault)
        self.clone = self.tmp / "clone"            # a copy of the vault repo, no database
        git_repo(self.clone, marker=True, formulas=True)
        self.wt = self.tmp / "wt"
        run(["git", "worktree", "add", "-q", "-b", "side", str(self.wt)], self.clone)
        self.home = self.tmp / "home"
        (self.home / ".polaris").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if k != "POLARIS_VAULT"}
        self.env["HOME"] = str(self.home)

    def configure(self, path: Path) -> None:
        (self.home / ".polaris" / "vault").write_text(f"{path}\n")

    def home_of(self, repo: Path, env=None):
        return run([sys.executable, str(SESSION), "home", "--repo-root", str(repo)], self.tmp,
                   env=env or self.env)

    def test_clone_worktree_without_database_resolves_to_the_configured_vault(self):
        self.configure(self.vault)
        r = self.home_of(self.wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith(f"SESSION_HOME=beads vault={self.vault} "), r.stdout)

    def test_polaris_vault_env_wins_over_the_config_file(self):
        other = self.tmp / "other"
        git_repo(other, marker=True)
        run([BD, "init", "--prefix", "o", "-q"], other)
        self.configure(self.vault)
        r = self.home_of(self.wt, env={**self.env, "POLARIS_VAULT": str(other)})
        self.assertTrue(r.stdout.startswith(f"SESSION_HOME=beads vault={other} "), r.stdout)

    def test_worktree_of_the_vault_resolves_to_its_main_checkout(self):
        self.configure(self.tmp / "nowhere")
        vwt = self.tmp / "vwt"
        run(["git", "worktree", "add", "-q", "-b", "w", str(vwt)], self.vault)
        r = self.home_of(vwt)
        self.assertTrue(r.stdout.startswith(f"SESSION_HOME=beads vault={self.vault} "), r.stdout)

    def test_clone_with_no_vault_anywhere_is_refused_not_written_locally(self):
        r = self.home_of(self.wt)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertNotIn("SESSION_HOME", r.stdout)
        self.assertIn(".polaris/vault", r.stderr)

    def test_lane_from_a_clone_worktree_writes_the_bead_and_lock_in_the_vault(self):
        self.configure(self.vault)
        r = run([sys.executable, str(SESSION), "lane", "--root", str(self.wt), "--worktree", str(self.wt),
                 "--repo", "wt", "--lane", "k", "--title", "t", "--next", "n"], self.tmp,
                env={**self.env, "POLARIS_SID": "s1"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.wt / ".beads" / "pm-lane.lock").exists())
        self.assertTrue((self.vault / ".beads" / "pm-lane.lock").exists())
        listed = run([BD, "list", "--label", "kind:lane", "--json"], self.vault, env=self.env).stdout
        self.assertIn("lane · t", listed)


if __name__ == "__main__":
    unittest.main()
