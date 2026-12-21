"""session_rake.py apply — a session path the base's .gitignore excludes is skipped, never fatal.

A scratch note under the session folders that origin/<default> ignores made `git add` refuse the
whole rake: no log of the day reached the default branch. The ignored path is now named
("ignored by <base> — not raked: <path>") and every other path is raked.

    pytest -q skills-suite/end/tests/test_session_rake_ignored.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_session_rake import HANDOFF, LOG23, RAKE, _remote, commit, git, rake, upstream, world  # noqa: E402

IGNORE = ".gitignore"


def test_an_ignored_session_path_is_named_and_the_rest_is_raked(tmp_path):
    work, other = world(tmp_path)
    commit(work, {LOG23: "v1\n", HANDOFF: "scratch\n"})
    tip = upstream(other, {IGNORE: "team/*/handoff/\n"})
    done = rake(work, "apply")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"ignored by origin/main — not raked: {HANDOFF}" in done.stdout, done.stdout
    changed = _remote(tmp_path, "diff", "--name-only", tip, RAKE).split()
    assert LOG23 in changed and HANDOFF not in changed, changed


def test_only_ignored_paths_push_nothing_and_leave_no_worktree(tmp_path):
    work, other = world(tmp_path)
    commit(work, {HANDOFF: "scratch\n"})
    upstream(other, {IGNORE: "team/*/handoff/\n"})
    done = rake(work, "apply")
    assert done.returncode == 0, done.stdout + done.stderr
    assert RAKE not in _remote(tmp_path, "branch", "--list"), "pushed a branch with nothing in it"
    assert not (tmp_path / "gh.log").exists(), "opened a PR with nothing in it"
    assert len(git(work, "worktree", "list").splitlines()) == 1, "the throwaway worktree was left"

