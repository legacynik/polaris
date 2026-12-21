"""session_commit.sh — a forbidden path in the set is dropped and named; the session log still lands.

Measured 2026-11-23 (a product repo, a /end close): the session passed `_polaris/state/current.md`
with its log; the whole commit was refused and the log stayed uncommitted in a worktree.

    python3 -m pytest skills-suite/end/tests/test_session_commit_forbidden.py
"""
from __future__ import annotations

import subprocess
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "scripts" / "session_commit.sh"
LOG = "_polaris/team/acme-dev/sessions/2026-11-23-@acme-dev.md"
COCKPIT = "_polaris/state/current.md"


def _repo(tmp: Path) -> Path:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp / "README").write_text("init\n")
    git("add", "README")
    git("commit", "-qm", "init")
    git("checkout", "-q", "-b", "feat/lane")
    for rel, text in ((LOG, "## 11:40 — session end\n"), (COCKPIT, "## Active Priorities\n")):
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_text(text)
    return tmp


def _committed(repo: Path) -> set[str]:
    out = subprocess.run(["git", "show", "--name-only", "--format=", "HEAD"], cwd=repo,
                         capture_output=True, text=True).stdout
    return {line for line in out.splitlines() if line}


def _run(repo: Path, mode: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", f'SESSION_COMMIT_LIB=1 . "{LIB}"; {mode} "{LOG}" "{COCKPIT}"'],
                          cwd=repo, capture_output=True, text=True)


def test_checkpoint_with_the_cockpit_in_the_set_still_commits_the_log(tmp_path):
    repo = _repo(tmp_path)
    done = _run(repo, "commit_checkpoint")
    assert LOG in _committed(repo), f"the session log did not land:\n{done.stderr}"
    assert COCKPIT not in _committed(repo), "the cockpit must never be committed"
    assert done.returncode == 2, f"a dropped path is a declared exit 2:\n{done.stderr}"
    assert COCKPIT in done.stderr, f"the dropped path was not named:\n{done.stderr}"


def test_close_with_the_cockpit_in_the_set_still_commits_the_log(tmp_path):
    repo = _repo(tmp_path)
    done = _run(repo, "commit_end")
    assert LOG in _committed(repo), f"the session log did not land:\n{done.stderr}"
    assert COCKPIT not in _committed(repo), "the cockpit must never be committed"
    assert done.returncode == 2 and COCKPIT in done.stderr, done.stderr


def test_only_forbidden_paths_commit_nothing_and_say_so(tmp_path):
    repo = _repo(tmp_path)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout
    done = subprocess.run(["bash", "-c", f'SESSION_COMMIT_LIB=1 . "{LIB}"; commit_checkpoint "{COCKPIT}"'],
                          cwd=repo, capture_output=True, text=True)
    after = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout
    assert head == after, "nothing may be committed when every path is forbidden"
    assert done.returncode == 2 and COCKPIT in done.stderr, done.stderr
