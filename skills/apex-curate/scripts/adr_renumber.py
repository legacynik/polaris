#!/usr/bin/env python3
"""Apply a signed ADR renumbering map: rename the files and rewrite every reference at once.

    adr_renumber.py --map 12:7,19:7,7:4 [--adr-dir docs/adr] [--root .] [--apply]
    adr_renumber.py --selfcheck

`old:new` pairs. A source whose file still exists is renamed (`0012-x.md` -> `0007-x.md`, its
`# 12.` title too); a source already merged away by hand only has its references rewritten.
References are `ADR-0012` / `ADR 0012` / `ADR-12` and the file's own basename, in every `*.md`
under --root. All replacements happen in one pass, so a permutation (12->7 while 7->4) never
chains. Without --apply it prints the plan and changes nothing. Exit 0 ok, 1 refused, 2 usage.
"""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path

NUM = re.compile(r"^(\d{1,4})-")


def num(name: str) -> int | None:
    m = NUM.match(name)
    return int(m.group(1)) if m else None


def parse_map(s: str) -> dict[int, int]:
    pairs = [p.split(":") for p in s.split(",") if p.strip()]
    return {int(a): int(b) for a, b in pairs}


def plan(m: dict[int, int], adr_dir: Path) -> tuple[dict[Path, Path], list[str]]:
    files = {n: p for p in adr_dir.glob("*.md") if (n := num(p.name)) is not None}
    renames = {files[o]: adr_dir / f"{n:04d}-{NUM.sub('', files[o].name)}" for o, n in m.items() if o in files}
    errors = []
    targets = [n for o, n in m.items() if o in files]
    for n in {t for t in targets if targets.count(t) > 1}:
        errors.append(f"two existing records map to {n:04d}: merge them by hand first")
    for o, n in m.items():
        if o in files and n in files and n not in m:
            errors.append(f"{n:04d} exists and does not move: {o:04d} cannot take its number")
    return renames, errors


def rewrite(text: str, m: dict[int, int], names: dict[str, str]) -> tuple[str, int]:
    alts = [re.escape(k) for k in sorted(names, key=len, reverse=True)] + [r"\bADR([- ])(0*)(\d+)\b"]
    count = 0

    def sub(x: re.Match) -> str:
        nonlocal count
        if x.group(0) in names:
            count += 1
            return names[x.group(0)]
        old = int(x.group(3))
        if old not in m:
            return x.group(0)
        count += 1
        width = len(x.group(2) + x.group(3)) if x.group(2) else 0  # keep zero-padding only if it was there
        return f"ADR{x.group(1)}{m[old]:0{width}d}"
    return re.sub("|".join(alts), sub, text), count


def run(m: dict[int, int], adr_dir: Path, root: Path, apply: bool) -> int:
    renames, errors = plan(m, adr_dir)
    if errors:
        print("\n".join(f"refused: {e}" for e in errors), file=sys.stderr)
        return 1
    names = {src.name: dst.name for src, dst in renames.items()}
    for src, dst in renames.items():
        print(f"rename {src.name} -> {dst.name}")
    for f in sorted(p for p in root.rglob("*.md") if ".git" not in p.parts):
        text = f.read_text(encoding="utf-8")
        new, n = rewrite(text, m, names)
        old = num(f.name) if f in renames else None
        if old is not None:
            new = re.sub(rf"^# {old}\.", f"# {m[old]}.", new, count=1, flags=re.M)
        if new != text:
            print(f"rewrite {f.relative_to(root)}: {n} reference(s)")
            if apply:
                f.write_text(new, encoding="utf-8")
    if apply:
        tmp = {src: src.with_name(src.name + ".renumber") for src in renames}
        for src, t in tmp.items():
            src.rename(t)
        for src, t in tmp.items():
            t.rename(renames[src])
    else:
        print("dry run: nothing changed (--apply to write)")
    return 0


def selfcheck() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); d = root / "docs" / "adr"; d.mkdir(parents=True)
        (d / "0004-old.md").write_text("# 4. Old\n")
        (d / "0007-queue.md").write_text("# 7. Queue\nSee ADR-0012.\n")
        (d / "0012-cache.md").write_text("# 12. Cache\nSupersedes ADR-0007.\n")
        (root / "README.md").write_text("[c](docs/adr/0012-cache.md) ADR-0007 ADR 12\n")
        assert run({12: 7, 7: 4}, d, root, True) == 1  # 0004 exists and does not move
        (d / "0004-old.md").unlink()
        assert run({12: 7, 7: 4}, d, root, True) == 0
        assert sorted(p.name for p in d.iterdir()) == ["0004-queue.md", "0007-cache.md"]
        assert (d / "0004-queue.md").read_text() == "# 4. Queue\nSee ADR-0007.\n"
        assert (d / "0007-cache.md").read_text() == "# 7. Cache\nSupersedes ADR-0004.\n"
        assert (root / "README.md").read_text() == "[c](docs/adr/0007-cache.md) ADR-0004 ADR 7\n"
    print("adr_renumber selfcheck: ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Apply a signed ADR renumbering map.")
    ap.add_argument("--map", help="old:new pairs, comma-separated")
    ap.add_argument("--adr-dir", type=Path, default=Path("docs/adr"))
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args(argv)
    if a.selfcheck:
        return selfcheck()
    if not a.map or not a.adr_dir.is_dir():
        print("adr_renumber: --map and an existing --adr-dir are required", file=sys.stderr)
        return 2
    return run(parse_map(a.map), a.adr_dir, a.root, a.apply)


if __name__ == "__main__":
    sys.exit(main())
