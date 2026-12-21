#!/usr/bin/env python3
"""pm_mode.py — which PM the session skills use here: Beads or Markdown (ADR 0002, "Product repos").

Usage: pm_mode.py --root <dir>
Prints one line:
  PM_MODE=beads                      config.yml at <root> carries `pm: beads` and bd answers there
  PM_MODE=beads vault=<v>            <root> is a clone of the vault without a database: bd answers
                                     in the vault pm_session.py resolves (never in the clone)
  PM_MODE=product-beads vault=<v> repo=<r>   a product repo whose session diary goes to the beads
                                     vault beside it (pm_session.py home): no session-log file, no cockpit
  PM_MODE=markdown reason=no marker  any other repo
  PM_MODE=error reason=<why>         the marker is set but bd is missing or does not answer: exit 2.
                                     The vault never falls back to Markdown (that flow writes the
                                     retired session files and cockpit); fix bd, then run again.
Only the vault sets the marker. Read as a line, never as YAML.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

MARKER = re.compile(r"^pm:\s*beads\s*(#.*)?$", re.M)
ERROR = "PM_MODE=error reason="
FIX = "config.yml says pm: beads; fix bd and run again, the vault stays in Beads mode"


def product_home(root: Path):
    """A product repo beside a beads vault keeps its session diary there (end/scripts/pm_session.py home)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "end" / "scripts"))
    try:
        import pm_session
        home = pm_session.home(str(root))
    except Exception:  # noqa: BLE001 — no answer is the Markdown mode, never a crash
        return None
    return home.replace("SESSION_HOME=beads", "PM_MODE=product-beads", 1) if home.startswith("SESSION_HOME=beads") else None


def mode(root: Path) -> str:
    config = root / "config.yml"
    if not (config.is_file() and MARKER.search(config.read_text(encoding="utf-8", errors="replace"))):
        return product_home(root) or "PM_MODE=markdown reason=no marker"
    bd = shutil.which("bd")
    if not bd:
        return f"{ERROR}bd missing on PATH ({FIX})"
    vault, suffix = root, ""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "end" / "scripts"))
    import pm_session
    if not pm_session.has_db(root):  # a clone or worktree: the vault holds the database
        try:
            vault = pm_session.vault_root(str(root))
        except Exception as e:  # noqa: BLE001 — no vault is an error, never the Markdown mode
            return f"{ERROR}{str(e)[:200]} ({FIX})"
        suffix = f" vault={vault}"
    try:
        r = subprocess.run([bd, "list", "--limit", "1", "--json"], cwd=vault, capture_output=True,
                           text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{ERROR}bd did not answer: {type(e).__name__} ({FIX})"
    if r.returncode:
        why = (r.stderr.strip().splitlines() or [f"exit {r.returncode}"])[-1][:200]
        return f"{ERROR}bd failed in {vault}: {why} ({FIX})"
    return "PM_MODE=beads" + suffix


def selfcheck() -> int:
    import tempfile
    assert MARKER.search("x: 1\npm: beads\n") and MARKER.search("pm: beads  # vault\n")
    assert not MARKER.search("pm: markdown\n") and not MARKER.search("  pm: beads\n")
    with tempfile.TemporaryDirectory() as tmp:
        assert mode(Path(tmp)) == "PM_MODE=markdown reason=no marker"
    print("pm_mode selfcheck ok")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pm_mode.py")
    ap.add_argument("--root", default=".")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args(argv)
    if a.selfcheck:
        return selfcheck()
    line = mode(Path(a.root))
    print(line)
    return 2 if line.startswith(ERROR) else 0


if __name__ == "__main__":
    sys.exit(main())
