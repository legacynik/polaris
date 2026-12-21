"""A cockpit lane line is refused where the session diary lives in Beads (lane-pm 5B): on 2026-12-09
an old-context product panel ran `state_upsert.py thread <repo>/_polaris/state/current.md` and the
script rewrote the retired cockpit although `pm_mode.py` said product-beads. A repo in Markdown mode
keeps its cockpit.

    python3 -m pytest skills-suite/end/tests/test_state_upsert_beads_refusal.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

UPSERT = Path(__file__).resolve().parents[1] / "scripts" / "state_upsert.py"
COCKPIT = "Updated: 2026-12-01 — @probe\n\n## Active Priorities\n\n1. old\n\n## Open\n\n- `lane-a` — old line\n"


def _repo(path: Path, config: str) -> Path:
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "."], cwd=path, check=True)
    (path / "config.yml").write_text(config)
    return path


def _upsert(cockpit: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(UPSERT), "thread", str(cockpit), "--owner", "probe",
                           "--now", "2026-12-09"], input="- `lane-a` — new line\n", capture_output=True,
                          text=True, timeout=60, env={**os.environ, "POLARIS_VAULT": ""})


def test_product_repo_beside_a_beads_vault_refuses_the_cockpit_line(tmp_path):
    _repo(tmp_path / "_polaris", "pm: beads\n")
    product = _repo(tmp_path / "product", "tracker:\n  github_repo: x/y\n")
    cockpit = product / "_polaris" / "state" / "current.md"
    cockpit.parent.mkdir(parents=True)
    cockpit.write_text(COCKPIT)
    r = _upsert(cockpit)
    assert r.returncode == 2, r.stdout + r.stderr
    assert cockpit.read_text() == COCKPIT
    assert "pm_session.py note" in r.stderr


def test_markdown_repo_still_gets_its_cockpit_line(tmp_path):
    product = _repo(tmp_path / "solo", "tracker:\n  github_repo: x/y\n")
    cockpit = product / "state" / "current.md"
    cockpit.parent.mkdir(parents=True)
    cockpit.write_text(COCKPIT)
    r = _upsert(cockpit)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "new line" in cockpit.read_text()
