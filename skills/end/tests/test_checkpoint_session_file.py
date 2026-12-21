"""checkpoint.sh resolves THIS session's diary file, so two panels of one login never share one.

    python3 -m pytest skills-suite/end/tests/test_checkpoint_session_file.py
"""
from __future__ import annotations

import os
import re
import subprocess
from datetime import date
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "checkpoint.sh"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _prepare(repo: Path, sid: str) -> str:
    done = subprocess.run(["bash", str(SCRIPT), "prepare"], cwd=repo, capture_output=True, text=True,
                          env={**os.environ, "POLARIS_SID": sid})
    found = re.search(r"^SESSION_LOG=(.*)$", done.stdout, re.M)
    assert found, done.stdout + done.stderr
    return found.group(1)


def test_each_session_gets_its_own_diary_file(tmp_path):
    _git(tmp_path, "init", "-q", ".")
    for key, value in (("polaris.login", "probe"), ("user.email", "p@x.test"), ("user.name", "P")):
        _git(tmp_path, "config", "--local", key, value)
    (tmp_path / "_polaris" / "state").mkdir(parents=True)
    (tmp_path / "_polaris" / "config.yml").write_text("")
    sessions = tmp_path / "_polaris" / "team" / "probe" / "sessions"
    one = _prepare(tmp_path, "aaaa1111-2222")
    two = _prepare(tmp_path, "bbbb3333-4444")
    assert re.fullmatch(rf"{re.escape(str(sessions))}/{date.today():%Y-%m-%d}-\d{{4}}-aaaa1111\.md", one), one
    assert re.fullmatch(rf"{re.escape(str(sessions))}/{date.today():%Y-%m-%d}-\d{{4}}-bbbb3333\.md", two), two
    sessions.mkdir(parents=True)
    Path(one).write_text("## 10:00 — first\n")
    assert _prepare(tmp_path, "aaaa1111-2222") == one
    assert _prepare(tmp_path, "") == str(sessions / f"{date.today():%Y-%m-%d}-@probe.md")
