"""checkpoint.sh in Beads mode on the layouts panels really use (5B.live, 2026-12-09): a product repo
beside the vault, a vault worktree, and the note shapes `end` writes at a close.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_beads_paths.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_checkpoint_beads_mode import END, _run, _verify, vault  # noqa: F401 — the fixture

pytestmark = pytest.mark.skipif(not shutil.which("bd"), reason="bd (Beads) not installed")


def note(root: Path, text: str, *repo: str) -> None:
    _run(root, sys.executable, str(END / "pm_session.py"), "note", "--root", str(root), "--login", "probe",
         "--text", text, *repo)


def test_a_close_note_verifies_by_its_title(vault):
    note(vault, "session end · pricing lane closed — Done: #12 merged · Next: none · Blocker: none")
    assert _verify(vault, "pricing lane closed").returncode == 0


def test_product_repo_verifies_on_the_vault_note(tmp_path):
    vault_dir = tmp_path / "_polaris"
    vault_dir.mkdir()
    for args in (("git", "init", "-q", "."), ("bd", "init", "--prefix", "v", "-q")):
        _run(vault_dir, *args)
    (vault_dir / "config.yml").write_text("pm: beads\n")
    app = tmp_path / "app"
    (app / "_polaris").mkdir(parents=True)
    (app / "_polaris" / "config.yml").write_text("name: app\n")
    _run(app, "git", "init", "-q", ".")
    _run(app, "git", "config", "--local", "polaris.login", "probe")
    assert _verify(app, "app work").returncode == 1
    note(vault_dir, "app work — Done: x", "--repo", "app")
    r = _verify(app, "app work")
    assert r.returncode == 0, r.stdout
    assert "no session log" not in r.stdout


def test_prepare_from_a_vault_worktree_retires_the_main_cockpit(vault):
    _run(vault, "git", "worktree", "add", "-q", str(vault / "wt"), "-b", "lane")
    cockpit = vault / "state" / "current.md"
    cockpit.parent.mkdir()
    cockpit.write_text("Updated: 2026-11-11\n")
    r = subprocess.run(["bash", str(END / "checkpoint.sh"), "prepare"], cwd=vault / "wt", capture_output=True,
                       text=True, timeout=180)
    assert "COCKPIT=retired" in r.stdout, r.stdout + r.stderr
    assert not cockpit.exists()
