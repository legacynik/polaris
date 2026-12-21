"""checkpoint.sh close gate — the close refuses while this session's scratch owes a harvest.

    python3 -m pytest skills-suite/end/tests/test_close_gates.py
"""
from __future__ import annotations

import os
import subprocess
from datetime import date, timedelta
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "checkpoint.sh"
TODAY = f"{date.today():%Y-%m-%d}"
SID = "abcdef12-3456-7890-abcd-ef1234567890"
ENV = {**{k: v for k, v in os.environ.items()
          if k not in ("POLARIS_VAULT", "POLARIS_SID", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID")},
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "CLAUDECODE": "1"}
CONTRACT = "outputs:\n  plan: docs/plans/<name>.md\n"


def _git(repo: Path, *args: str, env: dict | None = None) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env or ENV)


def _repo(tmp: Path, contract: str = CONTRACT) -> Path:
    """A checkout with a Polaris contract, last committed yesterday."""
    repo = tmp.resolve()
    _git(repo, "init", "-q", ".")
    for key, value in (("polaris.login", "probe"), ("user.email", "p@x.test"), ("user.name", "P")):
        _git(repo, "config", "--local", key, value)
    (repo / "_polaris").mkdir()
    (repo / "_polaris" / "config.yml").write_text(contract)
    _git(repo, "add", "-A")
    yesterday = f"{date.today() - timedelta(days=1):%Y-%m-%d}T12:00:00"
    _git(repo, "commit", "-qm", "x",
         env={**ENV, "GIT_AUTHOR_DATE": yesterday, "GIT_COMMITTER_DATE": yesterday})
    return repo


def _scratch(repo: Path, text: str, sid: str = SID) -> Path:
    path = repo / "_polaris" / "team" / "probe" / "sessions" / "scratch" / f"{TODAY}-{sid[:12]}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _run(repo: Path, *args: str, sid: str = SID, env: dict | None = None) -> tuple[int, str]:
    done = subprocess.run(["bash", str(SCRIPT), *args], cwd=repo, capture_output=True, text=True,
                          env=env if env is not None else {**ENV, "POLARIS_SID": sid})
    return done.returncode, done.stdout + done.stderr


def test_an_unharvested_scratch_refuses_the_close_until_harvest_done(tmp_path):
    repo = _repo(tmp_path)
    scratch = _scratch(repo, "the founder: never do X again\n")
    rc, out = _run(repo, "harvest-pending")
    assert rc == 1, out
    assert scratch.name in out and "harvest-slice" in out and "lesson_record.py" in out, out
    _run(repo, "harvest-done")
    rc, out = _run(repo, "harvest-pending")
    assert rc == 0, out


def test_a_scratch_nobody_chose_is_refused_never_passed(tmp_path):
    repo = _repo(tmp_path)
    _scratch(repo, "one session\n")
    _scratch(repo, "another session\n", sid="0123abcd-9876-0000")
    rc, out = _run(repo, "harvest-pending", sid="")
    assert rc == 1, out
    assert "POLARIS_SID" in out, out


def test_a_codex_close_owes_no_harvest_when_claude_sessions_wrote_scratch_today(tmp_path):
    # 2026-12-03: Codex runs no scratch stop hook; its /end stopped on HARVEST_PENDING=unknown
    # because two Claude sessions had written their scratch that day.
    repo = _repo(tmp_path)
    _scratch(repo, "one claude session\n")
    _scratch(repo, "another claude session\n", sid="0123abcd-9876-0000")
    codex = {k: v for k, v in ENV.items() if k != "CLAUDECODE"}
    rc, out = _run(repo, "harvest-pending", env=codex)
    assert rc == 0, out


def test_a_claude_close_finds_its_own_scratch_by_the_harness_session_id(tmp_path):
    repo = _repo(tmp_path)
    mine = _scratch(repo, "the founder: never do X again\n")
    _scratch(repo, "another session\n", sid="0123abcd-9876-0000")
    rc, out = _run(repo, "harvest-pending", env={**ENV, "CLAUDE_CODE_SESSION_ID": SID})
    assert rc == 1 and f"HARVEST_PENDING={mine}" in out, out


def test_a_checkpoint_verify_names_the_unharvested_diary_until_harvest_done(tmp_path):
    repo = _repo(tmp_path)
    _scratch(repo, "### 10:00 UTC · lane\nthe founder corrected the bar\n")
    rc, out = _run(repo, "verify", "t")
    assert rc != 0 and "diary has lines not yet in the daily log" in out, out
    _run(repo, "harvest-done")
    rc, out = _run(repo, "verify", "t")
    assert "diary has lines not yet in the daily log" not in out, out
