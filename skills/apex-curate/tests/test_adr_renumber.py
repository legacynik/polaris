"""adr_renumber.py applies a signed renumbering map from the CLI boundary.

A compaction renumbers an ADR set whose numbers other docs cite. Sequential find-and-replace
corrupts a permutation (12->7 while 7->4 turns the old 12 into 4); the script must rewrite in
one pass, write nothing on a dry run, and refuse a map that would overwrite a record.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "adr_renumber.py"


def fixture(root: Path) -> Path:
    d = root / "docs" / "adr"
    d.mkdir(parents=True)
    (d / "0007-queue.md").write_text("# 7. Queue\nSee ADR-0012.\n")
    (d / "0012-cache.md").write_text("# 12. Cache\nSupersedes ADR-0007. Absorbs ADR-0019.\n")
    (root / "ARCHITECTURE.md").write_text("[cache](docs/adr/0012-cache.md), ADR-0007, ADR-0019\n")
    return d


def cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root),
                           "--adr-dir", str(root / "docs" / "adr"), *args],
                          capture_output=True, text=True)


def snapshot(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_text() for p in root.rglob("*.md")}


def test_dry_run_changes_nothing(tmp_path):
    fixture(tmp_path)
    before = snapshot(tmp_path)
    r = cli(tmp_path, "--map", "12:7,7:4,19:7")
    assert r.returncode == 0 and "rename 0012-cache.md -> 0007-cache.md" in r.stdout
    assert snapshot(tmp_path) == before


def test_apply_permutes_numbers_without_chaining(tmp_path):
    fixture(tmp_path)
    assert cli(tmp_path, "--map", "12:7,7:4,19:7", "--apply").returncode == 0
    assert snapshot(tmp_path) == {
        "docs/adr/0004-queue.md": "# 4. Queue\nSee ADR-0007.\n",
        "docs/adr/0007-cache.md": "# 7. Cache\nSupersedes ADR-0004. Absorbs ADR-0007.\n",
        "ARCHITECTURE.md": "[cache](docs/adr/0007-cache.md), ADR-0004, ADR-0007\n",
    }


def test_refuses_to_take_a_number_that_stays(tmp_path):
    fixture(tmp_path)
    before = snapshot(tmp_path)
    r = cli(tmp_path, "--map", "12:7", "--apply")
    assert r.returncode == 1 and "0007 exists" in r.stderr
    assert snapshot(tmp_path) == before
