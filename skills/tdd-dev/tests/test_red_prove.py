"""`red_check.py prove` — GREEN, the declared break and verify in one call, one PASS/FAIL line.

The break is the anti-junk proof: a test that stays green with the production code broken catches
nothing, so `prove` fails there. The log it writes is the one `verify` (and every gate that calls
it: bugfix's fix_gate, implement-plan) already reads.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "red_check.py"
CALC = "RATE = 10\n\n\ndef price(q):\n    return q * RATE\n"
MISSING = "RATE = 10\n\n\ndef price(q):\n    return 0\n"
REAL = "from calc import price\n\n\ndef test_price():\n    assert price(3) == 30\n"
MIRROR = "import calc\n\n\ndef test_price():\n    assert calc.price(3) == 3 * calc.RATE\n"
RUN = "python3 -m pytest -q -p no:cacheprovider {}"


def cli(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root,
                          capture_output=True, text=True, timeout=300)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    for name, text in {"calc.py": MISSING, "test_real.py": REAL, "test_mirror.py": MIRROR,
                       ".gitignore": "__pycache__/\n*.jsonl\n"}.items():
        (root / name).write_text(text, encoding="utf-8")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                 ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
    return root


def red_then_fix(root: Path, test: str) -> None:
    """RED recorded on the missing behaviour, then the minimum code written."""
    out = cli(root, "record", "--test", test, "--cmd", RUN.format(test), "--out", "r.jsonl")
    assert out.returncode == 0 and "ROSSO" in out.stdout, out.stderr
    (root / "calc.py").write_text(CALC, encoding="utf-8")


def prove(root: Path, test: str, cmd: str | None = None) -> subprocess.CompletedProcess:
    return cli(root, "prove", "--test", test, "--cmd", cmd or RUN.format(test), "--log", "r.jsonl",
               "--file", "calc.py", "--old", "RATE = 10", "--new", "RATE = 11")


def test_green_and_a_red_break_pass_and_the_log_satisfies_verify_break(repo):
    red_then_fix(repo, "test_real.py")
    out = prove(repo, "test_real.py")
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.strip().splitlines() == [
        "PROVE PASS test_real.py · GREEN · break red (calc.py) · verify 0 -> r.jsonl"]
    check = cli(repo, "verify", "--log", "r.jsonl", "--test", "test_real.py", "--break")
    assert check.returncode == 0, check.stderr


def test_a_break_that_stays_green_fails_and_names_the_rewrite(repo):
    red_then_fix(repo, "test_mirror.py")
    out = prove(repo, "test_mirror.py")
    assert out.returncode == 1
    assert out.stdout.startswith("PROVE FAIL break: stays GREEN with calc.py broken"), out.stdout


def test_a_setup_error_at_green_is_not_a_result(repo):
    red_then_fix(repo, "test_real.py")
    (repo / "calc.py").write_text("RATE = 10\nimport nowhere_to_be_found\n", encoding="utf-8")
    out = prove(repo, "test_real.py")
    assert out.returncode == 1
    assert out.stdout.startswith("PROVE FAIL green: the runner did not speak"), out.stdout
    rows = [json.loads(x) for x in (repo / "r.jsonl").read_text().splitlines()]
    assert len(rows) == 1, "a setup error writes no row"


def test_the_production_file_is_unchanged_after_the_break(repo):
    red_then_fix(repo, "test_real.py")
    (repo / "calc.py").write_text(CALC + "# uncommitted work\n", encoding="utf-8")
    before = (repo / "calc.py").read_bytes()
    assert prove(repo, "test_real.py").returncode == 0
    assert (repo / "calc.py").read_bytes() == before
    rows = [json.loads(x) for x in (repo / "r.jsonl").read_text().splitlines()]
    assert [(r["rosso"], bool(r.get("break"))) for r in rows] == [(True, False), (False, False), (True, True)]
