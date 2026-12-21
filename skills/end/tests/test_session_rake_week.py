"""session_rake.py and the week plan, and a sync that waits on an open rake PR (2026-12-02: every
A product repo's `/end` printed «NOT closed» because the week plan committed on local main was never
raked, and because sync refused while the rake PR it had just opened waited for its merge).

    python3 -m pytest -q skills-suite/end/tests/test_session_rake_week.py
"""
from __future__ import annotations

import json

from test_session_rake import LOGIN, LOG23, RAKE, commit, git, rake, upstream, world

WEEK = f"team/{LOGIN}/weeks/2026-W49.md"
ROWS = "| S1 | a |\n| S2 | b |\n| S3 | c |\n"


def test_week_plan_on_local_main_is_merged_with_origin_and_main_syncs(tmp_path):
    work, other = world(tmp_path)
    upstream(other, {WEEK: ROWS})
    git(work, "pull", "-q")
    commit(work, {WEEK: ROWS.replace("| a |", "| a · done |")})   # this session ticks S1
    upstream(other, {WEEK: ROWS.replace("| c |", "| c · done |")})  # another session ticked S3

    done = rake(work, "apply")
    assert done.returncode == 0, done.stdout + done.stderr
    git(other, "fetch", "-q", "origin")
    assert git(other, "show", f"origin/{RAKE}:{WEEK}").splitlines() == \
        ["| S1 | a · done |", "| S2 | b |", "| S3 | c · done |"]

    git(other, "pull", "-q")
    git(other, "merge", "-q", "--squash", f"origin/{RAKE}")
    git(other, "commit", "-qm", "docs(sessions)")
    git(other, "push", "-q", "origin", "main")
    done = rake(work, "sync")
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(work, "rev-parse", "main") == git(work, "rev-parse", "origin/main")


def test_sync_waits_on_an_open_rake_pr_and_still_refuses_other_work(tmp_path):
    work, _ = world(tmp_path)
    commit(work, {LOG23: "## 10:00 — a log\n"})
    assert rake(work, "apply").returncode == 0
    before = git(work, "rev-parse", "main")
    (tmp_path / "gh.log.pr").write_text(json.dumps([{"headRefName": RAKE, "files": [{"path": LOG23}]}]))

    done = rake(work, "sync")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "open rake PR" in done.stdout
    assert git(work, "rev-parse", "main") == before

    commit(work, {"README": "other work\n"})
    done = rake(work, "sync")
    assert done.returncode == 1, done.stdout + done.stderr


def test_week_ticked_again_after_a_squash_merged_rake_merges_clean(tmp_path):
    work, other = world(tmp_path)
    upstream(other, {WEEK: ROWS})
    git(work, "pull", "-q")
    commit(work, {WEEK: ROWS.replace("| a |", "| a · done |")})   # session 1 ticks S1
    assert rake(work, "apply").returncode == 0
    git(other, "pull", "-q")
    git(other, "merge", "-q", "--squash", f"origin/{RAKE}")        # the founder squash-merges
    git(other, "commit", "-qm", "docs(sessions)")
    git(other, "push", "-q", "origin", "main")
    commit(work, {WEEK: ROWS.replace("| a |", "| a · done |").replace("| b |", "| b · done |")})

    done = rake(work, "apply")                                     # session 2, main never reset
    assert done.returncode == 0 and "conflict" not in done.stdout, done.stdout + done.stderr
    git(other, "fetch", "-q", "origin")
    assert git(other, "show", f"origin/{RAKE}:{WEEK}").splitlines() == \
        ["| S1 | a · done |", "| S2 | b · done |", "| S3 | c |"]


def test_week_ticked_again_after_a_rake_that_merged_a_concurrent_edit(tmp_path):
    rows = ROWS + "| S4 | d |\n| S5 | e |\n"   # git merge-file conflicts on adjacent rows: S5, not S3
    work, other = world(tmp_path)
    upstream(other, {WEEK: rows})
    git(work, "pull", "-q")
    commit(work, {WEEK: rows.replace("| a |", "| a · done |")})   # session 1 ticks S1
    upstream(other, {WEEK: rows.replace("| e |", "| e · done |")})  # meanwhile S5 ticked upstream
    assert rake(work, "apply").returncode == 0                     # the rake merges both
    git(other, "pull", "-q")
    git(other, "merge", "-q", "--squash", f"origin/{RAKE}")        # squash: matches no local version
    git(other, "commit", "-qm", "docs(sessions)")
    git(other, "push", "-q", "origin", "main")
    commit(work, {WEEK: rows.replace("| a |", "| a · done |").replace("| b |", "| b · done |")})

    done = rake(work, "apply")                                     # session 2, main never reset
    assert done.returncode == 0 and "conflict" not in done.stdout, done.stdout + done.stderr
    git(other, "fetch", "-q", "origin")
    assert git(other, "show", f"origin/{RAKE}:{WEEK}").splitlines() == \
        ["| S1 | a · done |", "| S2 | b · done |", "| S3 | c |", "| S4 | d |", "| S5 | e · done |"]
