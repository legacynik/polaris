"""session_rake.py also lands the lessons `end` commits on the vault's local default branch: five
stayed there between 30/11 and 01/12 2026 and local main stopped fast-forwarding (pol-mol-okh.5.1).

    python3 -m pytest -q skills-suite/end/tests/test_session_rake_lessons.py
"""
from __future__ import annotations

from pathlib import Path

from test_session_rake import LOG23, RAKE, commit, git, rake, upstream, world

LESSON = "records/lessons/2026-12-01-a-lesson-abc123.md"
DRAFT = "records/lessons/2026-12-01-not-merged-def456.md"
LEDGER = "records/occurrences.jsonl"


def test_lessons_on_the_local_default_branch_reach_origin_and_main_syncs(tmp_path):
    work, other = world(tmp_path)
    upstream(other, {LEDGER: '{"n": "A"}\n'})
    git(work, "pull", "-q")
    git(work, "checkout", "-qb", "feat")
    commit(work, {DRAFT: "a lesson still on its feature branch\n"})
    git(work, "checkout", "-q", "main")
    commit(work, {LESSON: "a lesson\n", LEDGER: '{"n": "A"}\n{"n": "B"}\n'})
    upstream(other, {LEDGER: '{"n": "A"}\n{"n": "C"}\n'})

    done = rake(work, "apply")
    assert done.returncode == 0, done.stdout + done.stderr
    git(other, "fetch", "-q", "origin")
    assert git(other, "show", f"origin/{RAKE}:{LESSON}") == "a lesson"
    # The shared ledger keeps origin's lines and gains the local one: nothing is overwritten.
    assert git(other, "show", f"origin/{RAKE}:{LEDGER}").splitlines() == \
        ['{"n": "A"}', '{"n": "C"}', '{"n": "B"}']
    assert DRAFT not in git(other, "ls-tree", "-r", "--name-only", f"origin/{RAKE}")

    git(other, "merge", "-q", "--squash", f"origin/{RAKE}")
    git(other, "commit", "-qm", "docs(sessions)")
    git(other, "push", "-q", "origin", "main")
    done = rake(work, "sync")
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(work, "rev-parse", "main") == git(work, "rev-parse", "origin/main")


def test_end_run_from_a_product_repo_also_rakes_the_declared_vault(tmp_path):
    for side in ("product", "vault"):
        (tmp_path / side).mkdir()
    product, _ = world(tmp_path / "product")
    vault, vault_other = world(tmp_path / "vault")
    git(product, "config", "--local", "polaris.vault", str(vault))
    commit(product, {LOG23: "product log\n"})
    commit(vault, {LESSON: "a lesson\n"})

    done = rake(product, "apply")
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(Path(product), "ls-remote", "--heads", "origin", RAKE), done.stdout
    git(vault_other, "fetch", "-q", "origin")
    assert git(vault_other, "show", f"origin/{RAKE}:{LESSON}") == "a lesson"
