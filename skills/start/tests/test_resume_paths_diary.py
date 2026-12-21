"""/start resumes from the newest session diary, whichever shape it has (one file per session, 2026-12-21)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "resume_paths.sh"


def test_diary_is_the_newest_session_file(tmp_path):
    for args in (["init", "-q", "."], ["config", "polaris.login", "ada"]):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True)
    (tmp_path / "_polaris").mkdir()
    (tmp_path / "_polaris" / "config.yml").write_text("")
    sessions = tmp_path / "_polaris" / "team" / "ada" / "sessions"
    sessions.mkdir(parents=True)
    (sessions / "2026-12-20-@ada.md").write_text("old")
    (sessions / "2026-12-21-0800-aaaaaaaa.md").write_text("morning")
    (sessions / "2026-12-21-1600-bbbbbbbb.md").write_text("afternoon")
    out = subprocess.run(["bash", "-c", f'eval "$(bash "{SCRIPT}")" && printf %s "$DIARY"'], cwd=tmp_path,
                         capture_output=True, text=True, env=os.environ).stdout
    assert Path(out).name == "2026-12-21-1600-bbbbbbbb.md"
