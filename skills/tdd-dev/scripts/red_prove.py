#!/usr/bin/env python3
"""red_prove.py — `red_check.py prove`: GREEN, the break, then verify, in one call.

After a recorded RED and the minimum code, three facts close a test: the same node passes on the
unchanged test file (GREEN), it turns red when the declared production text is broken (the break,
applied in a throwaway copy by `red_break.py`, so the real file is never written), and the log
holds RED → GREEN → red break on one hash (`verify --break`). Each step writes the rows it always
wrote, to the same log, so every existing verifier reads a `prove` log unchanged.

Prints one line: `PROVE PASS …` or `PROVE FAIL <step>: <cause> …`, with the log path.
Exit: 0 PASS · 1 FAIL · 2 usage. The suite is not run here: it runs once per slice.
"""
import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def _quiet(step, a):
    """Run one step with its own prints captured: (exit, last line it wrote to stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = step(a)
    lines = [x for x in err.getvalue().splitlines() if x.strip() and not x.startswith("warning:")]
    return rc, (lines[-1] if lines else out.getvalue().strip())


def _has_red(log: Path, test: str) -> bool:
    if not log.is_file():
        return False
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            return True  # a corrupt log is verify's to refuse, with its own words
        if row.get("test") == test and row.get("rosso") and not row.get("suite") and not row.get("break"):
            return True
    return False


def cmd_prove(a, steps) -> int:
    record, verify, brk = steps
    log = Path(a.log)

    def fail(step: str, why: str) -> int:
        print(f"PROVE FAIL {step}: {why} — {a.test} -> {log}")
        return 1

    if not _has_red(log, a.test):
        return fail("red", "no RED recorded for this test: `record` it before the production code")
    ns = argparse.Namespace(test=a.test, cmd=a.cmd, out=str(log))
    rc, why = _quiet(record, ns)
    if rc != 0:
        return fail("green", f"the runner did not speak ({why}); a setup error is neither RED nor GREEN")
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    if rows[-1].get("rosso"):
        return fail("green", "the test is still RED: the minimum code is not there yet")
    rc, why = _quiet(brk, argparse.Namespace(test=a.test, cmd=a.cmd, out=str(log), file=a.file,
                                             old=a.old, new=a.new, runner=a.runner, report=a.report))
    if rc == 1:
        return fail("break", f"stays GREEN with {a.file} broken: rewrite the test, never the break")
    if rc != 0:
        return fail("break", why)
    rc, why = _quiet(verify, argparse.Namespace(log=str(log), test=a.test, rompi=True, suite_cmd=None))
    if rc != 0:
        return fail("verify", why)
    print(f"PROVE PASS {a.test} · GREEN · break red ({a.file}) · verify 0 -> {log}")
    return 0


def add_parser(sub, steps) -> dict:
    """The `prove` subcommand; `steps` are red_check's own (record, verify, break)."""
    p = sub.add_parser("prove", help="GREEN, then the declared break (must turn red), then verify")
    for flag in ("--test", "--cmd", "--log", "--file", "--old", "--new"):
        p.add_argument(flag, required=True)
    p.add_argument("--runner", choices=("pytest", "vitest", "playwright"), default="pytest")
    p.add_argument("--report", help="relative JSON report path, vitest/playwright only")
    return {"prove": lambda a: cmd_prove(a, steps)}


def _selfcheck() -> int:
    """On a scratch repository: a real test proves, a mirror of the same code fails at the break,
    and the production file is left as it was."""
    tests = {"t_real.py": "from c import price\ndef test_p():\n    assert price(3) == 30\n",
             "t_mirror.py": "import c\ndef test_p():\n    assert c.price(3) == 3 * c.RATE\n"}
    script, expected = Path(__file__).resolve().parent / "red_check.py", {"t_real.py": 0, "t_mirror.py": 1}
    got = {}
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", d], check=True)
        for name, text in tests.items():
            (Path(d) / name).write_text(text)
        for t in tests:
            run = f"{sys.executable} -m pytest -q -p no:cacheprovider {t}"
            (Path(d) / "c.py").write_text("RATE = 10\n\ndef price(q):\n    return 0\n")
            subprocess.run([sys.executable, str(script), "record", "--test", t, "--cmd", run,
                            "--out", f"{t}.jsonl"], cwd=d, capture_output=True)
            code = "RATE = 10\n\ndef price(q):\n    return q * RATE\n"
            (Path(d) / "c.py").write_text(code)
            got[t] = subprocess.run([sys.executable, str(script), "prove", "--test", t, "--cmd", run,
                                     "--log", f"{t}.jsonl", "--file", "c.py", "--old", "RATE = 10",
                                     "--new", "RATE = 11"], cwd=d, capture_output=True).returncode
            intact = (Path(d) / "c.py").read_text() == code
    ok = got == expected and intact
    print(f"{'SELFCHECK OK' if ok else 'SELFCHECK ROSSO'} — exits {got}, file intact: {intact}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_selfcheck() if sys.argv[1:] == ["--selfcheck"] else 2)
