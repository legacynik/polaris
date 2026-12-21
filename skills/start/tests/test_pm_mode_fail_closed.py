"""The vault never falls back to Markdown mode (lane-pm 5B): with the marker `pm: beads` set and bd
missing or not answering, pm_mode.py exits non-zero with the reason, and checkpoint.sh stops instead
of running the Markdown flow (which writes session files and the cockpit).

    python3 -m pytest skills-suite/start/tests/test_pm_mode_fail_closed.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SUITE = Path(__file__).resolve().parents[2]
MODE = SUITE / "start" / "scripts" / "pm_mode.py"
CHECKPOINT = SUITE / "end" / "scripts" / "checkpoint.sh"


def _vault(tmp: Path) -> Path:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"}
    for args in (("init", "-q", "."), ("config", "--local", "polaris.login", "probe"),
                 ("config", "--local", "user.email", "p@x.test"), ("config", "--local", "user.name", "P")):
        subprocess.run(["git", *args], cwd=tmp, check=True, capture_output=True, env=env)
    (tmp / "config.yml").write_text("pm: beads\n")
    return tmp


def _broken_bd(tmp: Path) -> dict:
    """A bd that exists but does not answer (exit 1), first on PATH."""
    bin_dir = tmp / "fakebin"
    bin_dir.mkdir()
    bd = bin_dir / "bd"
    bd.write_text("#!/bin/sh\necho 'database not reachable' >&2\nexit 1\n")
    bd.chmod(0o755)
    return {**os.environ, "PATH": f"{bin_dir}:/usr/bin:/bin", "POLARIS_SID": "", "CLAUDE_CODE_SESSION_ID": ""}


@pytest.mark.parametrize("bd", ["missing", "not answering"])
def test_vault_with_marker_and_no_working_bd_fails_closed(tmp_path, bd):
    root = _vault(tmp_path)
    env = {**os.environ, "PATH": "/usr/bin:/bin"} if bd == "missing" else _broken_bd(tmp_path)
    r = subprocess.run([sys.executable, str(MODE), "--root", str(root)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert r.returncode != 0, r.stdout
    assert "markdown" not in r.stdout.lower()
    assert r.stdout.startswith("PM_MODE=error reason="), r.stdout


def test_checkpoint_prepare_stops_instead_of_markdown_flow_when_bd_is_broken(tmp_path):
    root = _vault(tmp_path)
    r = subprocess.run(["bash", str(CHECKPOINT), "prepare"], cwd=root, capture_output=True, text=True,
                       env=_broken_bd(tmp_path), timeout=120)
    assert r.returncode != 0, r.stdout
    assert "SESSION_LOG=" not in r.stdout and "CURRENT=" not in r.stdout, r.stdout
    assert "PM_MODE=error" in r.stdout + r.stderr
