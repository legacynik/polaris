"""checkpoint.sh in Beads mode (lane-pm plan 5B.live): the session note lives in a bead, so verify
reads the bead, not a session-log file, and the stale cockpit is retired, never a source.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_beads_mode.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

END = Path(__file__).resolve().parents[1] / "scripts"
pytestmark = pytest.mark.skipif(not shutil.which("bd"), reason="bd (Beads) not installed")


def _run(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, timeout=180,
                       env={**os.environ, "POLARIS_SID": "", "CLAUDE_CODE_SESSION_ID": ""})
    if check:
        assert r.returncode == 0, r.stdout + r.stderr
    return r


@pytest.fixture()
def vault(tmp_path: Path) -> Path:
    _run(tmp_path, "git", "init", "-q", ".")
    for key, value in (("polaris.login", "probe"), ("user.email", "p@x.test"), ("user.name", "P")):
        _run(tmp_path, "git", "config", "--local", key, value)
    (tmp_path / "config.yml").write_text("pm: beads\n")
    _run(tmp_path, "git", "add", "config.yml")
    _run(tmp_path, "git", "commit", "-qm", "init", "--no-verify")
    _run(tmp_path, "bd", "init", "--prefix", "t", "-q")
    return tmp_path


def _verify(vault: Path, title: str) -> subprocess.CompletedProcess:
    return _run(vault, "bash", str(END / "checkpoint.sh"), "verify", title, check=False)


def test_verify_beads_mode_passes_on_a_session_note(vault):
    _run(vault, sys.executable, str(END / "pm_session.py"), "note", "--root", str(vault), "--login", "probe",
         "--text", "probe title — Done: x · Next: none · Blocker: none")
    r = _verify(vault, "probe title")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no session log" not in r.stdout
    assert "session note" in r.stdout


def test_verify_beads_mode_fails_without_a_note(vault):
    r = _verify(vault, "never noted")
    assert r.returncode == 1, r.stdout
    assert "no session note" in r.stdout
    assert "no session log" not in r.stdout


def test_prepare_beads_mode_names_no_session_log_or_cockpit(vault):
    r = _run(vault, "bash", str(END / "checkpoint.sh"), "prepare")
    assert "SESSION_HOME=beads" in r.stdout
    assert "SESSION_LOG=none" in r.stdout and "CURRENT=none" in r.stdout


def test_retire_cockpit_removes_the_stale_file_in_beads_mode(vault):
    cockpit = vault / "state" / "current.md"
    cockpit.parent.mkdir()
    cockpit.write_text("Updated: 2026-11-11\n## Active Priorities\n1. old\n")
    cmd = (sys.executable, str(END / "pm_session.py"), "retire-cockpit", "--root", str(vault))
    first = _run(vault, *cmd)
    assert "retired" in first.stdout and not cockpit.exists()
    assert "nothing to retire" in _run(vault, *cmd).stdout


def test_retire_cockpit_refuses_outside_beads_mode(tmp_path):
    (tmp_path / "config.yml").write_text("name: x\n")
    cockpit = tmp_path / "state" / "current.md"
    cockpit.parent.mkdir()
    cockpit.write_text("Updated: x\n")
    r = _run(tmp_path, sys.executable, str(END / "pm_session.py"), "retire-cockpit", "--root", str(tmp_path),
             check=False)
    assert r.returncode == 2 and cockpit.exists()
