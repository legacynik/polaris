#!/usr/bin/env python3
"""The one resolver of the vault a repository declares: `session_gate.py vault --root R`.

It printed more once: `open`, `note`, `close`, `reinsert` and `chain` drove the session engine
of the ContextPack, retired with it (ADR 0003, 2026-12-10). What stays is the lookup `end`
uses to find the declared vault's scripts — `$POLARIS_VAULT` first, then `polaris.vault` —
printed as one path, or an empty line when this repository declares none.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _brief_parts import _vault  # noqa: E402


def _selfcheck() -> int:
    """`vault` run as the doors run it: a declared vault is printed, none is an empty line."""
    import os
    import subprocess
    import tempfile
    env = {k: v for k, v in os.environ.items() if k != "POLARIS_VAULT"}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    with tempfile.TemporaryDirectory() as d:
        root, vault = Path(d) / "repo", Path(d) / "vault"
        vault.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)

        def door(**extra: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, __file__, "vault", "--root", str(root)],
                                  capture_output=True, text=True, env=env | extra)
        bare, declared = door(), door(POLARIS_VAULT=str(vault))
        ok = [(bare.returncode, bare.stdout) == (0, "\n"),
              (declared.returncode, declared.stdout.strip()) == (0, str(vault))]
    print(f"session_gate selfcheck: {sum(ok)}/{len(ok)} branches OK")
    return 0 if all(ok) else 1


def main() -> int:
    if sys.argv[1:] == ["--selfcheck"]:
        return _selfcheck()
    ap = argparse.ArgumentParser(description="the vault this repository declares")
    ap.add_argument("command", choices=["vault"])
    ap.add_argument("--root", default=".", help="the Polaris root of THIS worktree")
    opts = ap.parse_args()
    print(_vault(Path(opts.root)) or "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
