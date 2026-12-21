"""checkpoint.sh never falls back to the Markdown flow when it cannot read the PM mode (lane-pm 5B):
a pm_mode.py that crashes, or a python3 that prints a warning to stderr first, must stop the command
in a beads vault, not run the flow that writes session files and the cockpit.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_mode_unreadable.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

CHECKPOINT = Path(__file__).resolve().parents[1] / "scripts" / "checkpoint.sh"


def _vault(tmp: Path) -> Path:
    root = tmp / "vault"
    root.mkdir()
    for args in (("init", "-q", "."), ("config", "--local", "polaris.login", "probe"),
                 ("config", "--local", "user.email", "p@x.test"), ("config", "--local", "user.name", "P")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "config.yml").write_text("pm: beads\n")
    return root


def _python_wrapper(tmp: Path, body: str) -> dict:
    """A python3 first on PATH: `body` runs before the real interpreter for pm_mode.py calls."""
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    py = bin_dir / "python3"
    py.write_text(f"#!/bin/sh\ncase \"$1\" in *pm_mode.py) {body} ;; esac\nexec {sys.executable} \"$@\"\n")
    py.chmod(0o755)
    bd = shutil.which("bd")
    path = f"{bin_dir}:{os.path.dirname(bd)}:/usr/bin:/bin" if bd else f"{bin_dir}:/usr/bin:/bin"
    return {**os.environ, "PATH": path, "POLARIS_SID": "", "CLAUDE_CODE_SESSION_ID": ""}


@pytest.mark.parametrize("body", ["echo 'warning: shim' >&2", "echo boom >&2; exit 1"],
                         ids=["stderr-first", "crash"])
def test_prepare_stops_when_the_mode_cannot_be_read(tmp_path, body):
    root = _vault(tmp_path)
    r = subprocess.run(["bash", str(CHECKPOINT), "prepare"], cwd=root, capture_output=True, text=True,
                       env=_python_wrapper(tmp_path, body), timeout=120)
    assert "SESSION_LOG=" not in r.stdout or "SESSION_LOG=none" in r.stdout, r.stdout
    assert "CURRENT=" not in r.stdout or "CURRENT=none" in r.stdout, r.stdout
