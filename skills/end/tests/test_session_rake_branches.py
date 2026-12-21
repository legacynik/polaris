"""session_rake.py — a rake PR that cannot merge, and two sessions writing the same handoff
(a product repo, 2026-12-03: product-app#3126 grew on the branch of #3125, squash-merged an hour
before, and conflicted; the Claude and the Codex session of the day both wrote
`handoff/2026-12-03.md` and the rake kept only the newer).

    python3 -m pytest -q skills-suite/end/tests/test_session_rake_branches.py
"""
from __future__ import annotations

import subprocess

from test_session_rake_week import WEEK
from test_session_rake import HANDOFF, LOG23, LOG24, RAKE, commit, git, rake, upstream, world


def _merges_clean(repo, ours: str, theirs: str) -> bool:
    return subprocess.run(["git", "merge-tree", "--write-tree", ours, theirs], cwd=repo,
                          capture_output=True).returncode == 0


def test_after_its_pr_was_squash_merged_the_day_s_rake_pr_still_merges(tmp_path):
    rows = "| S1 | a |\n| S2 | b |\n| S3 | c |\n| S4 | d |\n| S5 | e |\n"
    work, other = world(tmp_path)
    upstream(other, {WEEK: rows})
    git(work, "pull", "-q")
    commit(work, {WEEK: rows.replace("| a |", "| a · done |")})          # tick S1
    assert rake(work, "apply").returncode == 0
    git(other, "pull", "-q")
    git(other, "merge", "-q", "--squash", f"origin/{RAKE}")            # merged, branch kept on origin
    git(other, "commit", "-qm", "docs(sessions)")
    git(other, "push", "-q", "origin", "main")
    (tmp_path / "gh.log.pr").unlink()                                  # no open PR any more
    upstream(other, {WEEK: rows.replace("| a |", "| a · done |").replace("| d |", "| d · done |")})
    commit(work, {WEEK: rows.replace("| a |", "| a · done |").replace("| b |", "| b · done |")})

    done = rake(work, "apply")                                         # tick S2, same day

    assert done.returncode == 0, done.stdout + done.stderr
    git(other, "fetch", "-q", "origin")
    assert _merges_clean(other, "origin/main", f"origin/{RAKE}"), git(other, "log", "--oneline", "--graph", "--all")
    assert git(other, "show", f"origin/{RAKE}:{WEEK}").splitlines()[:4] == \
        ["| S1 | a · done |", "| S2 | b · done |", "| S3 | c |", "| S4 | d · done |"]


def test_two_sessions_writing_the_same_handoff_both_reach_the_rake(tmp_path):
    work, _ = world(tmp_path)
    commit(work, {HANDOFF: "# Handoff — lane margine\n\nRelease 1 in prod.\n"})
    git(work, "checkout", "-qb", "feat")
    commit(work, {HANDOFF: "# Handoff — Day Zero\n\nC0 still open.\n", LOG24: "## 12:00 — x\n"})
    git(work, "checkout", "-q", "main")

    done = rake(work, "apply")

    assert done.returncode == 0, done.stdout + done.stderr
    git(work, "fetch", "-q", "origin")
    text = git(work, "show", f"origin/{RAKE}:{HANDOFF}")
    assert "Release 1 in prod." in text and "C0 still open." in text, text
