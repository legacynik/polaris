#!/usr/bin/env python3
"""session_rake.py — bring every day's session log to the default branch the same day.

`session_commit.sh` commits session logs where the panel runs (2026-09-04). Two costs followed: on
a repository's main checkout the checkpoints pile up on the LOCAL default branch until `git pull`
no longer fast-forwards, and on a feature branch the day's log waits days for that branch to merge.
The rake fixes both without touching where a checkpoint lands (founder, 2026-10-26):

  plan   read-only. Commits on ANY local branch, not on origin/<default>, that touch only
         `<root>/team/<login>/{sessions,handoff}/` or `<root>/lanes/` (one row per open lane and its
         data; a deleted row is deleted upstream; a lane path in a commit with code still rakes): per path the newest version (commit, branch),
         the branches that carry them, and every commit that ALSO touches other paths ("mixed").
         On the local default branch only, the lessons `end` commits there count too
         (`<root>/records/lessons/` and `occurrences.jsonl`), and the week plan
         (`team/<login>/weeks/`), merged three-way with origin's: a conflict is named, never forced.
         On a feature branch they land with it.
  apply  the newest version of each path that origin/<default> does not already hold, committed
         pathspec-only in a throwaway worktree on origin/<default>, pushed as
         `chore/sessions-<login>-<date>`, ONE PR opened or updated. Merged only with `--merge`
         AND `session.rake_merge: true` in config.yml (a repo whose hook routes merges through
         /shipol keeps the default, false).
  sweep  apply, after snapshotting the session logs and lane rows left uncommitted in EVERY worktree
         of the repository into throwaway refs (deleted after): a panel stopped before `end` still
         lands. Run by the PM at its close or daily; the panels' working trees are never touched.
  sync   the local default branch only: when every commit it has beyond origin/<default> is a
         session, lesson or week commit whose paths are identical upstream, `reset --keep` it there
         (main worktree) or move the ref (`branch -f`, not checked out). Paths an open rake PR
         carries are a reminder, exit 0: the PR still has to merge. Anything else changes nothing.

apply and sync then do the same in the vault this repository declares (`session_gate.py vault`):
`end` in a product repository commits its lessons there. The worse exit code wins.

ROOT and LOGIN resolve as in start/scripts/resume_paths.sh: `<top>/_polaris` when it holds
config.yml, else the top (the repo IS the vault); `git config --local polaris.login`, else gh.
Exit: 0 done or nothing to do · 1 refused, with the reason · 2 usage.
    session_rake.py plan|apply|sync [--no-fetch] [--merge] | --selfcheck
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace


class Refused(Exception):
    pass


def git(*args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True)
    if check and done.returncode:
        raise Refused(f"git {' '.join(args[:3])}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip() if done.returncode == 0 else ""


def gh(*args: str, cwd: str) -> str:
    try:
        done = subprocess.run(["gh", *args], cwd=cwd, capture_output=True, text=True)
    except OSError:
        raise Refused("gh is not available — the branch is pushed, open the PR by hand")
    if done.returncode:
        raise Refused(f"gh {' '.join(args[:2])}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def blob_id(rev_path: str) -> str:
    return git("rev-parse", "--verify", "-q", rev_path, check=False)


def files_of(sha: str) -> list[str]:
    out = git("diff-tree", "--no-commit-id", "--name-only", "-r", "-z", "--root", sha)
    return [f for f in out.split("\0") if f]


def default_branch() -> str:
    head = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD", check=False)
    if head.startswith("origin/"):
        return head[len("origin/"):]
    for c in ("main", "master"):
        if blob_id(f"refs/remotes/origin/{c}"):
            return c
    raise Refused("no origin/<default> branch — nothing to rake against")


def context(fetch: bool) -> SimpleNamespace:
    top = Path(git("rev-parse", "--show-toplevel"))
    rel = "_polaris/" if (top / "_polaris" / "config.yml").is_file() else ""
    if not (top / rel / "config.yml").is_file():
        raise Refused(f"no Polaris contract under {top}")
    login = git("config", "--local", "--get", "polaris.login", check=False)
    if not login:
        try:
            login = subprocess.run(["gh", "api", "user", "--jq", ".login"],
                                   capture_output=True, text=True).stdout.strip()
        except OSError:
            login = ""
    if not login:
        raise Refused("cannot resolve login — git config --local polaris.login <login>")
    if fetch:
        git("fetch", "-q", "origin")
    d = default_branch()
    return SimpleNamespace(top=top, rel=rel, config=top / rel / "config.yml", login=login, default=d,
                           base=f"origin/{d}", prefixes=tuple(f"{rel}team/{login}/{k}/"
                                                              for k in ("sessions", "handoff"))
                           + (f"{rel}lanes/",),
                           ledger=f"{rel}records/occurrences.jsonl", week=f"{rel}team/{login}/weeks/",
                           records=(f"{rel}records/lessons/", f"{rel}records/occurrences.jsonl",
                                    f"{rel}team/{login}/weeks/"))


ENTRY = re.compile(r"^## (\d{1,2}):(\d{2}) — ", re.M)
# The contract root's .gitattributes: the merge after a rake (a feature branch whose log already
# reached main) adds both sides' lines instead of conflicting. Relative to the file's directory.
UNION_ATTRS = ("team/*/sessions/*.md merge=union", "team/*/handoff/*.md merge=union")


def text_at(rev_path: str) -> str | None:
    done = subprocess.run(["git", "cat-file", "blob", rev_path], capture_output=True)
    return done.stdout.decode("utf-8", "surrogateescape") if done.returncode == 0 else None


def split(text: str) -> tuple[str, list[str]]:
    """(preamble, entries): a session log is append-only, one `## HH:MM — ` entry at a time."""
    starts = [m.start() for m in ENTRY.finditer(text)]
    if not starts:
        return text, []
    return text[:starts[0]], [text[a:b].rstrip() for a, b in zip(starts, starts[1:] + [len(text)])]


def covered(text: str, upstream: str | None) -> bool:
    """Every entry of `text` is already in `upstream`: nothing of it would be lost."""
    pre, entries = split(text)
    up_pre, up_entries = split(upstream or "")
    return set(entries) <= set(up_entries) and (not pre.strip() or pre.strip() == up_pre.strip())


def ledger_union(texts: list[str]) -> str:
    """The shared append-only ledger: the first text (origin's) as it is, then the lines it lacks."""
    lines = texts[0].splitlines()
    for line in (x for t in texts[1:] for x in t.splitlines()):
        if line not in lines:
            lines.append(line)
    return "\n".join(lines) + "\n"


def merge3(ctx, path: str, mine: str | None, up: str | None) -> str | None:
    """The week plan is edited row by row on every branch: local default and origin merged
    three-way, `None` on a conflict. A missing side is an empty file. The base is `week_base`: a
    squash-merged rake PR never makes the local commits ancestors of origin, so the merge-base
    alone is older than what both sides share."""
    enc = lambda s: (s or "").encode("utf-8", "surrogateescape")
    out = merge_file(enc(mine), week_base(ctx, path, enc(up)), enc(up))
    return None if out is None else out.decode("utf-8", "surrogateescape")


def merge_file(mine: bytes, base: bytes, up: bytes) -> bytes | None:
    with tempfile.TemporaryDirectory() as d:
        files = []
        for name, data in (("mine", mine), ("base", base), ("up", up)):
            f = Path(d) / name
            f.write_bytes(data)
            files.append(str(f))
        done = subprocess.run(["git", "merge-file", "-p", *files], capture_output=True)
    return done.stdout if done.returncode == 0 else None


def week_base(ctx, path: str, up: bytes) -> bytes:
    """The newest version of `path` in local default's history that origin already holds: merging
    it into origin from the merge-base changes nothing. A rake that merged a concurrent upstream edit
    leaves origin with a text no local version equals, so blob identity alone misses it. The
    merge-base's version when none is held."""
    def text(rev: str) -> bytes:
        done = subprocess.run(["git", "cat-file", "blob", f"{rev}:{path}"], capture_output=True)
        return done.stdout if done.returncode == 0 else b""
    mb = git("merge-base", f"refs/heads/{ctx.default}", ctx.base, check=False)
    first = text(mb) if mb else b""
    for c in (git("log", "--format=%H", f"refs/heads/{ctx.default}", "--", path, check=False) or "").split():
        local = text(c)
        if local == up or merge_file(local, first, up) == up:
            return local
    return first


def union(texts: list[str]) -> str:
    """Every entry once, in time order (a stable sort: on a tie, origin's order first)."""
    pre = next((split(t)[0] for t in texts if split(t)[0].strip()), "")
    entries: list[str] = []
    for t in texts:
        entries += [e for e in split(t)[1] if e not in entries]
    entries.sort(key=lambda e: tuple(int(x) for x in ENTRY.match(e).groups()))
    return (pre.rstrip() + "\n\n" if pre.strip() else "") + "\n\n".join(entries) + "\n"


def scan(ctx) -> tuple[dict, dict, list, list]:
    """(todo {path: (content, [sha])} not yet upstream, session {sha: [branch]}, mixed [sha],
    older [path]). A log made of entries is the union of origin and each branch's newest
    version; any other file, the newest version, never one older than origin's.
    Only commits touching a session path are listed at all: a stale branch costs one rev-list."""
    carriers: dict[str, list[str]] = {}
    for b in git("for-each-ref", "--format=%(refname:short)", "refs/heads/").split():
        ours = ctx.prefixes + (ctx.records if b == ctx.default else ())
        for sha in git("rev-list", "--no-merges", b, "--not", ctx.base, "--", *ours).split():
            carriers.setdefault(sha, []).append(b)
    newest, per_branch, mixed, session = {}, {}, [], {}
    for sha, branches in carriers.items():
        files = files_of(sha)
        ours = [f for f in files if f.startswith(
            ctx.prefixes + (ctx.records if ctx.default in branches else ()))]
        if not ours:
            continue
        if len(ours) < len(files):
            lane = [f for f in ours if f.startswith(ctx.prefixes[2])]  # lane data committed with code
            if not lane:
                mixed.append(sha)
                continue
            ours = lane
        session[sha] = branches
        ct = int(git("show", "-s", "--format=%ct", sha))
        for f in ours:
            if f not in newest or ct > newest[f][0]:
                newest[f] = (ct, sha)
            for b in branches:
                if ct > per_branch.setdefault(f, {}).get(b, (0, ""))[0]:
                    per_branch[f][b] = (ct, sha)
    todo, older = {}, []
    for p, (ct, sha) in sorted(newest.items()):
        up = text_at(f"{ctx.base}:{p}")
        tips = sorted(set(per_branch[p].values()))
        versions = [(s, text_at(f"{s}:{p}")) for _, s in tips]
        if p.startswith(ctx.week):
            merged = merge3(ctx, p, text_at(f"refs/heads/{ctx.default}:{p}"), up)
            if merged is None:
                print(f"conflict with {ctx.base} — not raked, merge it by hand: {p}")
            elif merged != (up or ""):
                todo[p] = (merged, [s for s, _ in versions])
            continue
        texts = [tx for _, tx in versions if tx]
        if p.startswith(ctx.prefixes[1]) and len(set(texts)) > 1:
            # two sessions of the day (a Claude and a Codex lane) wrote the same handoff: keep both
            doc = up or ""
            for tx in texts:
                if not set(tx.splitlines()) <= set(doc.splitlines()):
                    doc = (doc.rstrip("\n") + "\n\n---\n\n" if doc.strip() else "") + tx
            if doc != (up or ""):
                todo[p] = (doc if doc.endswith("\n") else doc + "\n", [s for s, _ in versions])
            continue
        if p == ctx.ledger:
            whole = ledger_union([up or "", *(t for _, t in versions if t)])
            if set(whole.splitlines()) != set((up or "").splitlines()):
                todo[p] = (whole, [s for s, _ in versions])
            continue
        if any(t and split(t)[1] for _, t in versions):
            new = [(s, t) for s, t in versions if t is not None and not covered(t, up)]
            if new:
                todo[p] = (union([up or ""] + [t for _, t in new]), [s for s, _ in new])
            continue
        gone = not blob_id(f"{sha}:{p}")
        if gone and not (p.startswith(ctx.prefixes[2]) and blob_id(f"{ctx.base}:{p}")):
            continue  # deleted here (only a lane row's deletion travels upstream)
        if not gone and blob_id(f"{sha}:{p}") == blob_id(f"{ctx.base}:{p}"):
            continue  # already upstream byte for byte
        # A kept, squash-merged branch still carries an old version: never rake it over a newer one.
        if int(git("log", "-1", "--format=%ct", ctx.base, "--", p) or 0) >= ct:
            older.append(p)
            continue
        todo[p] = (None if gone else text_at(f"{sha}:{p}"), [sha])
    return todo, session, mixed, older


def plan(ctx) -> tuple[dict, dict]:
    todo, session, mixed, older = scan(ctx)
    for p, (content, shas) in todo.items():
        print(f"rake{'' if content is not None else ' (delete)'}: {p} <- {sources(shas, session)}")
    for p in older:
        print(f"older than {ctx.base} — not raked: {p}")
    for sha in mixed:
        subject = git("show", "-s", "--format=%s", sha)
        print(f"mixed — not raked: {sha[:10]} {subject!r} touches session and other paths")
    if session:
        print(f"branches with session commits: {', '.join(sorted({b for v in session.values() for b in v}))}")
    if not todo:
        print(f"nothing to rake — origin/{ctx.default} holds every session path")
    return todo, session


def sources(shas: list[str], session: dict) -> str:
    return ", ".join(f"{s[:10]} ({', '.join(session[s])})" for s in shas)


def rake_merge(config: Path) -> bool:
    """`session.rake_merge` — line-based like review_tier.py: one flat key, no YAML loader."""
    inside = False
    for line in config.read_text(errors="replace").splitlines():
        if re.match(r"^\S", line):
            inside = line.split("#")[0].strip() == "session:"
            continue
        m = re.match(r"^\s+rake_merge:\s*(\S+)", line) if inside else None
        if m:
            return m.group(1).strip("\"'").lower() == "true"
    return False


def apply(ctx, merge: bool) -> int:
    todo, session = plan(ctx)
    if not todo:
        return 0
    today = date.today().isoformat()
    branch = f"chore/sessions-{ctx.login}-{today}"
    start = ctx.base
    if git("ls-remote", "--heads", "origin", branch):  # same day again: the PR's branch grows
        git("fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
        start = f"origin/{branch}"
    wt = tempfile.mkdtemp(prefix="session-rake-")
    try:
        git("worktree", "add", "-q", "--detach", wt, start)
        if start != ctx.base:
            catch_up(ctx, wt, todo)
        # a path the base's .gitignore excludes (scratch notes) never lands: `git add` would refuse
        for p in git("-C", wt, "check-ignore", "--no-index", "--", *todo, check=False).splitlines():
            print(f"ignored by {ctx.base} — not raked: {p}")
            todo.pop(p, None)
        if not todo:
            return 0
        for p, (content, _) in todo.items():
            if content is None:
                (Path(wt) / p).unlink(missing_ok=True)
                continue
            (Path(wt) / p).parent.mkdir(parents=True, exist_ok=True)
            (Path(wt) / p).write_bytes(content.encode("utf-8", "surrogateescape"))
        paths = list(todo)
        attrs = Path(wt) / ctx.rel / ".gitattributes"
        have = attrs.read_text().splitlines() if attrs.is_file() else []
        missing = [line for line in UNION_ATTRS if line not in have]
        if missing:
            attrs.write_text("".join(f"{line}\n" for line in have + missing))
            paths.append(f"{ctx.rel}.gitattributes")
        # a deletion the day's branch already carries matches nothing: `git add` would stop at it
        gone = [q for q in paths if not (Path(wt) / q).exists()]
        if gone:
            git("-C", wt, "rm", "-q", "--cached", "--ignore-unmatch", "--", *gone)
        if len(gone) < len(paths):
            git("-C", wt, "add", "--", *(q for q in paths if q not in gone))
        staged = git("-C", wt, "diff", "--cached", "--name-only", "--", *paths).splitlines()
        if staged:
            git("-C", wt, "commit", "-q", "-m", f"docs(sessions): @{ctx.login} session logs {today}",
                "--", *staged)
        if git("-C", wt, "rev-parse", "HEAD") != git("rev-parse", start):
            git("-C", wt, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    finally:
        git("worktree", "remove", "--force", wt, check=False)
        shutil.rmtree(wt, ignore_errors=True)
        git("worktree", "prune", check=False)
    body = (f"Session logs and lessons of @{ctx.login} raked to `{ctx.default}` by `end` (docs only).\n\n"
            + "\n".join(f"- `{p}` ← {sources(shas, session)}" for p, (_, shas) in todo.items()))
    cwd = str(ctx.top)
    number = gh("pr", "list", "--head", branch, "--state", "open", "--json", "number",
                "--jq", ".[0].number // empty", cwd=cwd)
    if number:
        gh("pr", "edit", number, "--body", body, cwd=cwd)
        print(f"PR #{number} updated: {branch}")
    else:
        print(gh("pr", "create", "--base", ctx.default, "--head", branch,
                 "--title", f"docs(sessions): @{ctx.login} session logs {today}", "--body", body, cwd=cwd))
    if merge and rake_merge(ctx.config):
        gh("pr", "merge", branch, "--squash", "--delete-branch", cwd=cwd)
        print(f"merged: {branch}")
    elif merge:
        print("not merged — session.rake_merge is not true in config.yml; the PR stays open")
    return 0


def upstream_holds(ctx, path: str, mine: str | None, up: str | None) -> bool:
    """A log or ledger whose content is all upstream counts as upstream: the rule `apply` rakes by."""
    if path == ctx.ledger:
        return mine is not None and up is not None and set(mine.splitlines()) <= set(up.splitlines())
    if path.startswith(ctx.week):
        return up is not None and merge3(ctx, path, mine, up) == up
    return bool(mine and up and split(mine)[1] and covered(mine, up))


def sync(ctx) -> int:
    local = f"refs/heads/{ctx.default}"
    extra = git("rev-list", local, "--not", ctx.base).split() if blob_id(local) else []
    if not extra:
        print(f"{ctx.default} has nothing beyond {ctx.base} — nothing to sync")
        return 0
    touched = set()
    for sha in extra:
        if len(git("rev-list", "--parents", "-n1", sha).split()) > 2:
            raise Refused(f"{sha[:10]} is a merge commit on {ctx.default} — nothing changed")
        files = files_of(sha)
        other = [f for f in files if not f.startswith(ctx.prefixes + ctx.records)]
        if other:
            raise Refused(f"{sha[:10]} on {ctx.default} touches {other[0]}, not a session or lesson path "
                          "— nothing changed")
        touched.update(files)
    differ = [p for p in sorted(touched) if blob_id(f"{local}:{p}") != blob_id(f"{ctx.base}:{p}")
              and not upstream_holds(ctx, p, text_at(f"{local}:{p}"), text_at(f"{ctx.base}:{p}"))]
    pending = open_rake_paths(ctx) if differ else None
    if differ and pending is not None and set(differ) <= pending:
        print(f"{ctx.default} kept: {', '.join(differ)} wait in an open rake PR — merge it, then sync")
        return 0
    if differ:
        raise Refused(f"differs from {ctx.base}: {', '.join(differ)} — rake it (apply) and merge "
                      "first; nothing changed")
    worktrees = git("worktree", "list", "--porcelain").split("\n\n")
    holders = [w.splitlines()[0][len("worktree "):] for w in worktrees if f"branch {local}" in w]
    if holders and holders[0] == worktrees[0].splitlines()[0][len("worktree "):]:
        git("-C", holders[0], "reset", "--keep", ctx.base)
    elif holders:
        raise Refused(f"{ctx.default} is checked out in {holders[0]} — run sync there; nothing changed")
    else:
        git("branch", "-f", ctx.default, ctx.base)
    print(f"{ctx.default} -> {ctx.base}: {len(extra)} session commit(s) already upstream dropped")
    return 0


def catch_up(ctx, wt: str, todo: dict) -> None:
    """The day's branch grows, but origin moved under it (its earlier PR squash-merged, other
    sessions raked): merge origin in first, so the PR never conflicts (product-app#3126). A
    session path in conflict takes the content just computed against origin, which already holds
    origin's lines; any other conflicted path takes origin's version. Nothing is force-pushed."""
    done = subprocess.run(["git", "-C", wt, "merge", "-q", "--no-ff", "--no-edit", ctx.base],
                          capture_output=True, text=True)
    if done.returncode == 0:
        return
    for p in git("-C", wt, "diff", "--name-only", "--diff-filter=U").splitlines():
        if p in todo and todo[p][0] is None:  # a lane row closed here and changed upstream: closed wins
            git("-C", wt, "rm", "-q", "--", p)
            continue
        if p in todo:
            (Path(wt) / p).write_bytes(todo[p][0].encode("utf-8", "surrogateescape"))
        else:
            git("-C", wt, "checkout", "--theirs", "--", p)
        git("-C", wt, "add", "--", p)
    if git("-C", wt, "diff", "--name-only", "--diff-filter=U"):
        git("-C", wt, "merge", "--abort", check=False)
        raise Refused(f"cannot bring {ctx.base} into the rake branch — nothing pushed")
    git("-C", wt, "commit", "-q", "--no-edit")


def open_rake_paths(ctx) -> set[str] | None:
    """Paths the login's open rake PRs carry; `None` when gh cannot say (sync then refuses)."""
    try:
        out = gh("pr", "list", "--state", "open", "--search", f"head:chore/sessions-{ctx.login}-",
                 "--json", "headRefName,files", cwd=str(ctx.top))
        prs = json.loads(out or "[]")
        return {f["path"] for pr in prs if pr["headRefName"].startswith(f"chore/sessions-{ctx.login}-")
                for f in pr.get("files", [])}
    except (Refused, ValueError, KeyError, TypeError):
        return None


def declared_vault() -> str:
    """The vault this repository declares, empty when there is none or this is the vault itself."""
    gate = Path(__file__).resolve().parents[2] / "start" / "scripts" / "session_gate.py"
    top = git("rev-parse", "--show-toplevel", check=False)
    if not top:
        return ""
    vault = ""
    if gate.is_file():
        vault = subprocess.run([sys.executable, str(gate), "vault", "--root", top],
                               capture_output=True, text=True).stdout.strip()
    vault = vault or git("config", "--get", "polaris.vault", check=False)
    if not vault or not Path(vault).is_dir():
        return ""
    vault_top = git("-C", vault, "rev-parse", "--show-toplevel", check=False)
    return "" if not vault_top or Path(vault_top).resolve() == Path(top).resolve() else vault_top


SWEEP = "refs/heads/polaris-sweep/"
BOT = {"GIT_AUTHOR_NAME": "polaris sweep", "GIT_AUTHOR_EMAIL": "sweep@polaris.invalid",
       "GIT_COMMITTER_NAME": "polaris sweep", "GIT_COMMITTER_EMAIL": "sweep@polaris.invalid"}


def snapshot_worktrees(ctx) -> list[str]:
    """One throwaway ref per worktree whose session or lane paths are uncommitted: HEAD plus those
    paths, built in a private index. The worktree, its index and its branch are never touched."""
    refs = []
    blocks = [b for b in git("worktree", "list", "--porcelain").split("\n\n") if b.strip()]
    for n, block in enumerate(blocks):
        path = block.splitlines()[0][len("worktree "):]
        if "\nbare" in block or not Path(path).is_dir():
            continue
        status = subprocess.run(["git", "-C", path, "status", "--porcelain", "-z", "-uall", "--no-renames",
                                 "--", *ctx.prefixes], capture_output=True, text=True).stdout
        paths = [e[3:] for e in status.split("\0") if len(e) > 3]
        head = git("-C", path, "rev-parse", "--verify", "-q", "HEAD", check=False)
        if not paths or not head:
            continue
        # dated by the files, not by the sweep: a row refreshed before its lane closed elsewhere stays
        # older than main's deletion, and scan's "older" rule keeps it from coming back
        when = max((Path(path, q).stat().st_mtime for q in paths if Path(path, q).exists()), default=0)
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, **BOT, "GIT_INDEX_FILE": str(Path(d) / "index")}
            if when:
                env["GIT_COMMITTER_DATE"] = env["GIT_AUTHOR_DATE"] = f"@{int(when)} +0000"
            run = lambda *a: subprocess.run(["git", "-C", path, *a], env=env, capture_output=True,
                                            text=True, check=True).stdout.strip()
            run("read-tree", head)
            run("add", "-A", "-f", "--", *paths)
            sha = run("commit-tree", run("write-tree"), "-p", head, "-m", f"sweep: {path}")
        git("update-ref", f"{SWEEP}{n}", sha)
        refs.append(f"{SWEEP}{n}")
        print(f"swept: {len(paths)} uncommitted path(s) from {path}")
    return refs


def once(a) -> int:
    try:
        ctx = context(fetch=not a.no_fetch)
        if a.command == "plan":
            plan(ctx)
            return 0
        if a.command == "sweep":
            refs = snapshot_worktrees(ctx)
            try:
                return apply(ctx, a.merge)
            finally:
                for ref in refs:
                    git("update-ref", "-d", ref, check=False)
        return apply(ctx, a.merge) if a.command == "apply" else sync(ctx)
    except (Refused, subprocess.CalledProcessError) as why:
        print(f"session_rake {a.command}: refused — {why}", file=sys.stderr)
        return 1


def selfcheck() -> int:
    """The three answers sync can give, on a throwaway origin and clone — the real script, run."""
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    log = "team/probe/sessions/2026-10-26-@probe.md"
    with tempfile.TemporaryDirectory() as d:
        def run(cwd, *a, script=False):
            cmd = [sys.executable, __file__, *a] if script else ["git", *a]
            return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)

        def put(repo, path, text, push=False):
            (Path(repo) / path).parent.mkdir(parents=True, exist_ok=True)
            (Path(repo) / path).write_text(text)
            run(repo, "add", "--", path)
            run(repo, "commit", "-qm", path)
            if push:
                run(repo, "push", "-q", "origin", "HEAD:main")
            return run(repo, "rev-parse", "HEAD").stdout.strip()

        run(d, "init", "-q", "--bare", "-b", "main", "o.git")
        run(d, "init", "-q", "-b", "main", "seed")
        run(f"{d}/seed", "remote", "add", "origin", f"{d}/o.git")
        put(f"{d}/seed", "config.yml", "session:\n  rake_merge: false\n", push=True)
        run(d, "clone", "-q", f"{d}/o.git", "w")
        w = f"{d}/w"
        run(w, "config", "--local", "polaris.login", "probe")
        put(w, log, "only here\n")
        cases = [("a local-only log is raked", "rake: " + log in run(w, "plan", script=True).stdout)]
        put(f"{d}/seed", log, "only here\n", push=True)
        pinned = put(w, "README", "local work\n")
        cases.append(("a non-session commit refuses sync",
                      run(w, "sync", script=True).returncode == 1
                      and run(w, "rev-parse", "main").stdout.strip() == pinned))
        run(w, "reset", "-q", "--keep", "HEAD~1")
        done = run(w, "sync", script=True)
        cases.append(("an upstream session log is dropped",
                      done.returncode == 0 and run(w, "rev-parse", "main").stdout
                      == run(w, "rev-parse", "origin/main").stdout))
    for name, ok in cases:
        print(("ok   " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in cases) else 1


def main() -> int:
    if sys.argv[1:] == ["--selfcheck"]:
        return selfcheck()
    ap = argparse.ArgumentParser(prog="session_rake.py")
    ap.add_argument("command", choices=("plan", "apply", "sweep", "sync"))
    ap.add_argument("--no-fetch", action="store_true", help="skip `git fetch origin`")
    ap.add_argument("--merge", action="store_true",
                    help="apply: merge the PR, only where config.yml sets session.rake_merge: true")
    a = ap.parse_args()
    vault = "" if a.command == "plan" else declared_vault()
    code = once(a)
    if vault:  # one side refusing never keeps the other from landing
        print(f"vault: {vault}", flush=True)
        os.chdir(vault)
        code = max(code, once(a))
    return code


if __name__ == "__main__":
    sys.exit(main())
