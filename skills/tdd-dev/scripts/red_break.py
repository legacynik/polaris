#!/usr/bin/env python3
"""red_break.py — the declared BREAK, applied: does the test catch the defect it guards?

A recorded RED proves a test failed once, not that it fails when the code it protects breaks:
a mirror test (expected value computed by the implementation) has a clean RED→GREEN chain and
catches nothing. `red_check.py break` copies the working tree as it is (tracked and untracked,
never ignored; `venv`, `.venv`, `node_modules` linked so the repository's own commands start),
runs the command once unbroken — it must pass there, or a red would be the copy's, not the
break's — then replaces one exact text, present once, in one production file and runs it again
from the same subfolder. The real tree is never written: the target must resolve inside the copy.

Pytest runs load `red_break_probe.py` (`-p`, through PYTEST_ADDOPTS and PYTHONPATH). Opt-in Vitest
and Playwright runs write their own structured JSON report inside the copy; a stale report is
deleted before every run. The real tree is read before and after:
any change there throws the run away as inconclusive. A red is a catch only if pytest's own facts say the NAMED test failed with a
check raised in test code (`red_break_report.py`); a crash, an assert in production code, another
test's failure, a skipped test, an import from the real tree, or a native runner crash is inconclusive.

Exit: 0 the test turns red (recorded) · 1 it stays green (recorded: it proves nothing about that
code) · 2 refused or inconclusive (nothing recorded). Limits: one replacement per break; a full
copy per break (~3 s on 9k files) and two runs; a test that writes next to an imported real-tree
file, or a workspace link into the real tree (`node_modules`), is not caught.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import red_break_copy as copy_src  # noqa: E402  — the throwaway copy and its bytecode
import red_break_report as report  # noqa: E402  — the verdict, from what pytest itself reported


refused = report.refused  # `verify --break`: what the break rows say, read in red_break_report

_SHELL_VALUE = r"(?:'[^']*'|\"[^\"]*\"|[^\s;&|]+)"
_OUTPUT_FILE = re.compile(rf"(?<!\S)--outputFile(?:=|\s+){_SHELL_VALUE}")
_NATIVE_CACHES = {".vite-temp", ".vite", ".vitest"}


def _has_reporter(command: str, name: str) -> bool:
    value = rf"(?:{re.escape(name)}|'{re.escape(name)}'|\"{re.escape(name)}\")"
    return re.search(rf"(?<!\S)--reporter(?:=|\s+){value}(?=\s|$)", command) is not None


def _vitest_command(command: str, native: Path) -> str:
    """Reuse a registered Vitest JSON command, changing only its report destination in the copy."""
    outputs = list(_OUTPUT_FILE.finditer(command))
    if len(outputs) > 1:
        raise ValueError("Vitest command contains more than one --outputFile")
    destination = f"--outputFile={shlex.quote(str(native))}"
    command = _OUTPUT_FILE.sub(destination, command, count=1) if outputs else f"{command} {destination}"
    if not _has_reporter(command, "default"):
        command += " --reporter=default"
    if not _has_reporter(command, "json"):
        command += " --reporter=json"
    return command


def _native_node_modules(root: Path, base: Path, linked: list[str]) -> None:
    """Keep dependencies linked, but give native runners private writable cache directories."""
    for rel in linked:
        if Path(rel).name != "node_modules":
            continue
        source, proxy = (root / rel).resolve(), base / rel
        if not source.is_dir() or not proxy.is_symlink():
            continue
        proxy.unlink()
        proxy.mkdir()
        for entry in source.iterdir():
            if entry.name not in _NATIVE_CACHES:
                os.symlink(entry, proxy / entry.name, target_is_directory=entry.is_dir())
        for cache in _NATIVE_CACHES:
            (proxy / cache).mkdir()


def _stop(kind: str, why: str) -> int:
    print(f"break {kind}: {why}", file=sys.stderr)
    return 2


def _target(a, root: Path, here: Path) -> tuple[str, str] | int:
    """(repository-relative production file, its text) or the refusal's exit code."""
    path, test = here / a.file, here / a.test.split("::")[0]
    real = path.resolve()
    if path.is_symlink() or not real.is_relative_to(root) or copy_src.TOOLS & set(real.relative_to(root).parts):
        return _stop("refused", f"{a.file} is a link, outside the repository or in a linked tool folder")
    if report.looks_like_test(real.relative_to(root)):
        return _stop("refused", f"{a.file} is test code (test_*, *_test, conftest.py or under tests/): "
                                "a break there proves nothing about the code — break production code")
    if test.exists() and real.exists() and os.path.samefile(real, test):
        return _stop("refused", "the break edits the test itself: it would prove nothing about the code")
    try:
        text = real.read_bytes().decode("utf-8") if real.is_file() else ""
    except UnicodeDecodeError:
        return _stop("refused", f"{a.file} is not UTF-8 text")
    if a.old == a.new or text.count(a.old) != 1:
        return _stop("refused", f"{a.file} must hold the old text exactly once, and new must differ "
                                f"(found {text.count(a.old)})")
    return real.relative_to(root).as_posix(), text


def _command(a, tmp: Path, where: tuple[Path, Path, list[str]], native: Path | None = None) -> str:
    """The command, from the copy's subfolder, with the probe loaded and no bytecode written."""
    root, here, extra = where
    cwd = tmp / "tree" / here.relative_to(root)
    if native is not None:
        command = str(a.cmd).strip()
        if a.runner == "vitest":
            command = _vitest_command(command, native)
        else:
            command = (f"PLAYWRIGHT_JSON_OUTPUT_FILE={shlex.quote(str(native))} {command} "
                       "--reporter=json")
        return f"cd {shlex.quote(str(cwd))} && {command}"
    (tmp / "probe").mkdir()
    shutil.copy2(Path(__file__).resolve().parent / f"{report.PROBE}.py", tmp / "probe")
    path = ":".join([str(tmp / "probe"), *extra])
    return (f'export PYTEST_ADDOPTS="$PYTEST_ADDOPTS -o pythonpath={shlex.quote(str(tmp / "probe"))} '
            f'-p {report.PROBE}" '
            f'PYTHONPATH={shlex.quote(path)}"${{PYTHONPATH:+:$PYTHONPATH}}" PYTHONDONTWRITEBYTECODE=1 UV_NO_SYNC=1 '
            f"RED_BREAK_REPORT={shlex.quote(str(tmp / 'report.jsonl'))} RED_BREAK_REAL={shlex.quote(str(root))}; "
            f"cd {shlex.quote(str(cwd))} && {str(a.cmd).strip()}")


def _native_report(a, base: Path, run_dir: Path) -> Path | int:
    """A fresh JSON report inside the copy, addressed relative to the command's cwd."""
    raw = Path(a.report or "")
    if not a.report or raw.is_absolute() or ".." in raw.parts or raw.suffix.lower() != ".json":
        return _stop("refused", "native --report must be a relative .json path without ..")
    path = (run_dir / raw).resolve()
    if not path.is_relative_to(base.resolve()) or path.exists():
        return _stop("refused", "native --report must name a new file inside the throwaway copy")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _execute(a, cmd: str, run):
    """Pytest keeps the shared console-signature guard; native runners prove their result in JSON."""
    if a.runner == "pytest":
        return run(cmd)
    try:
        completed = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=3600)
    except subprocess.TimeoutExpired:
        return None
    return completed, None


def _trial(a, where: tuple[Path, Path, tuple[str, str]], run):
    """Unbroken run (the named test must pass), then the broken one, in one throwaway copy:
    (completed run, red) or an exit code."""
    root, here, (rel, text) = where
    with tempfile.TemporaryDirectory(prefix="red-break-") as tmp:
        tmp = Path(tmp).resolve()
        base, file, rest = tmp / "tree", *a.test.partition("::")[::2]
        linked = copy_src.copy(root, base)
        extra = copy_src.pythonpath(root, base, linked)
        if a.runner != "pytest":
            _native_node_modules(root, base, linked)
        if (base / rel).is_symlink() or not (base / rel).is_file() or not (base / rel).resolve().is_relative_to(base):
            return _stop("refused", f"{rel} is not a file of the copy (ignored by git?): the break would create it")
        run_dir = base / here.relative_to(root)
        native = None if a.runner == "pytest" else _native_report(a, base, run_dir)
        if isinstance(native, int):
            return native
        cmd = _command(a, tmp, (root, here, extra), native)
        named = ((tmp / "report.jsonl", ((run_dir / file).resolve(), rest), base) if native is None else
                 (native, a.runner, ((run_dir / file).resolve(), rest), base))
        if (control := _verdict(_execute(a, cmd, run), named)) is not False:
            return control if control is not True else _stop(
                "inconclusive", "the named test does not pass in the copy without the break "
                                "(an ignored file, git or a path it needs is missing there)")
        copy_src.write(base, base / rel, text.replace(a.old, a.new))
        return _verdict(_execute(a, cmd, run), named, keep=True)


def _verdict(esito, named: tuple, keep: bool = False):
    """The probe's word on the named test (then its report is removed for the next run)."""
    if esito is None:
        red, why = None, report.NO_REPORT if len(named) == 3 else report.NATIVE_NO_REPORT
    else:
        red, why = report.verdict(*named) if len(named) == 3 else report.native_verdict(named[0], *named[1:])
    named[0].unlink(missing_ok=True)
    if red is None:
        return _stop("inconclusive", why)
    return (esito[0], red) if keep else red


def cmd_break(a, run, sha) -> int:
    """`run` and `sha` are red_check's own: one verdict on whether the runner spoke, one hash."""
    here = Path.cwd().resolve()
    top = "".join(copy_src.git(here, "rev-parse", "--show-toplevel")).strip()
    if not top or not str(a.cmd).strip():
        return _stop("refused", "not inside a git checkout" if not top else "--cmd is empty")
    root = Path(top).resolve()
    if top in str(a.cmd) or str(root) in str(a.cmd):
        return _stop("refused", "the command names the real repository's path: it would run there, not in the copy")
    if a.runner != "pytest" and "::" not in a.test:
        return _stop("refused", "native break requires --test FILE::exact test name")
    if a.runner == "pytest" and a.report:
        return _stop("refused", "--report is only used with --runner vitest or playwright")
    target = _target(a, root, here)
    if isinstance(target, int):
        return target
    before = copy_src.snapshot(root)
    esito = _trial(a, (root, here, target), run)
    if moved := copy_src.changed(root, before):
        return _stop("inconclusive", f"the real tree changed during the break ({', '.join(moved[:3])}): the command "
                                     "wrote outside the copy (a runner that syncs, like `uv run`?) or someone else edited it")
    return esito if isinstance(esito, int) and not isinstance(esito, bool) else _record(a, (target[0], esito), sha)


def _record(a, found: tuple, sha) -> int:
    """Append the break row; 0 when the test turned red, 1 when it stayed green."""
    rel, (r, rosso) = found
    entry = {"ts": datetime.now(timezone.utc).isoformat(), "test": a.test, "cmd": str(a.cmd).strip(),
             "exit": r.returncode, "tail": ((r.stdout or "") + (r.stderr or ""))[-800:], "rosso": rosso,
             "file_sha": sha(Path(a.test.split("::")[0])), "break": {"file": rel, "old": a.old, "new": a.new}}
    if a.runner != "pytest":
        entry.update({"runner": a.runner, "evidence_class": "native_assertion"})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with Path(a.out).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if not rosso:
        print(f"break: {a.test} stays GREEN with {rel} broken — it proves nothing about that code", file=sys.stderr)
        return 1
    print(f"break: ROSSO with {rel} broken -> {a.out}")
    return 0


def add_parser(sub, verify, own: tuple) -> dict:
    """The `break` subcommand and the opt-in `verify --break` (existing callers unchanged); returns
    the action, bound to red_check's own `(run, sha)`."""
    verify.add_argument("--break", dest="rompi", action="store_true", help="also require a red break after GREEN")
    b = sub.add_parser("break", help="applies the declared BREAK in a copy: the test must turn red")
    for flag in ("--test", "--cmd", "--out", "--file", "--old", "--new"):
        b.add_argument(flag, required=True)
    b.add_argument("--runner", choices=("pytest", "vitest", "playwright"), default="pytest",
                   help="structured BREAK evidence runner (default: pytest)")
    b.add_argument("--report", help="relative JSON report path required by native runners")
    return {"break": lambda a: _guarded(a, own)}


def _guarded(a, own: tuple) -> int:
    """A crash of the tool is inconclusive (2), never the GREEN verdict's exit 1 (round 6)."""
    try:
        return cmd_break(a, *own)
    except (OSError, ValueError) as exc:  # ValueError: UnicodeError, a broken report line
        return _stop("inconclusive", f"the tool could not finish: {type(exc).__name__}: {exc}")


def _selfcheck() -> int:
    """The whole point, on a scratch repository: a real test turns red under the break, a mirror
    of the same code stays green and is named, and the real tree is left as it was."""
    code = "RATE = 10\n\ndef price(q):\n    return q * RATE\n"
    tests = {"t_real.py": "from c import price\ndef test_p():\n    assert price(3) == 30\n",
             "t_mirror.py": "import c\ndef test_p():\n    assert c.price(3) == 3 * c.RATE\n"}
    script, expected = Path(__file__).resolve().parent / "red_check.py", {"t_real.py": 0, "t_mirror.py": 1}
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "c.py").write_text(code)
        for name, text in tests.items():
            (Path(d) / name).write_text(text)
        subprocess.run(["git", "init", "-q", d], check=True)
        got = {t: subprocess.run([sys.executable, str(script), "break", "--test", t, "--out", "o.jsonl",
                                  "--cmd", f"{sys.executable} -m pytest -q -p no:cacheprovider {t}",
                                  "--file", "c.py", "--old", "RATE = 10", "--new", "RATE = 11"],
                                 cwd=d, capture_output=True, text=True).returncode for t in tests}
        intact = (Path(d) / "c.py").read_text() == code
    ok = got == expected and intact
    print(f"{'SELFCHECK OK' if ok else 'SELFCHECK ROSSO'} — exits {got}, tree intact: {intact}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_selfcheck() if sys.argv[1:] == ["--selfcheck"] else 2)
