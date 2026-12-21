"""session_commit.sh --end — a path inside the declared vault (another git repository) is committed
THERE, by pathspec, on the vault's default branch; anywhere else outside this repository it is refused.

    python3 -m pytest skills-suite/end/tests/test_session_commit_vault.py
"""
from __future__ import annotations

import os
import subprocess
from datetime import date
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "session_commit.sh"
ENV = {**{k: v for k, v in os.environ.items() if k != "POLARIS_VAULT"},
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
LOG = "team/probe/sessions/log.md"
LESSON = "records/lessons/2026-11-17-a-lesson-abc123.md"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True, env=ENV).stdout.strip()


def _init(repo: Path) -> Path:
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main", ".")
    for key, value in (("polaris.login", "probe"), ("user.email", "p@x.test"), ("user.name", "P")):
        _git(repo, "config", "--local", key, value)
    (repo / "README").write_text("x\n")
    _git(repo, "add", "README")
    _git(repo, "commit", "-qm", "init")
    return repo


def _setup(tmp: Path) -> tuple[Path, Path]:
    tmp = tmp.resolve()
    product, vault = _init(tmp / "product"), _init(tmp / "vault")
    _git(product, "config", "--local", "polaris.vault", str(vault))
    _git(vault, "config", "--local", "polaris.login", "someone-else")
    (product / LOG).parent.mkdir(parents=True)
    (product / LOG).write_text("## 10:00 — entry\n")
    (vault / LESSON).parent.mkdir(parents=True)
    (vault / LESSON).write_text("---\ntitle: a lesson\n---\n")
    return product, vault


def _end(product: Path, *paths: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(SCRIPT), "--end", *paths], cwd=product,
                          capture_output=True, text=True, env=ENV)


def _committed(repo: Path) -> list[str]:
    return _git(repo, "show", "--name-only", "--format=", "HEAD").split()


def test_a_vault_lesson_is_committed_in_the_vault_with_the_session_message(tmp_path):
    product, vault = _setup(tmp_path)
    done = _end(product, LOG, str(vault / LESSON))
    assert done.returncode == 0, done.stderr
    assert _committed(product) == [LOG]
    assert _committed(vault) == [LESSON], done.stdout + done.stderr
    assert _git(vault, "log", "-1", "--format=%s") == \
        f"chore(polaris): session handoff {date.today():%Y-%m-%d} @probe"


def test_a_vault_off_its_default_branch_is_refused_and_the_rest_lands(tmp_path):
    product, vault = _setup(tmp_path)
    _git(vault, "switch", "-q", "-c", "feat/other")
    done = _end(product, LOG, str(vault / LESSON))
    assert done.returncode == 2, done.stdout + done.stderr
    assert "feat/other" in done.stderr, done.stderr
    assert _committed(product) == [LOG]
    assert LESSON not in _committed(vault)


def test_a_path_in_a_repo_that_is_not_the_vault_is_refused(tmp_path):
    product, _ = _setup(tmp_path)
    stranger = _init(tmp_path.resolve() / "stranger")
    (stranger / "note.md").write_text("x\n")
    done = _end(product, LOG, str(stranger / "note.md"))
    assert done.returncode == 2, done.stdout + done.stderr
    assert "not inside the declared vault" in done.stderr, done.stderr
    assert _committed(product) == [LOG]
    assert _committed(stranger) == ["README"]
