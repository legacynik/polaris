#!/usr/bin/env python3
"""pm_session.py — the session log in Beads mode (ADR 0002, lane-pm plan phase 4).

Usage: pm_session.py note --root <dir> --login L --text T [--bead ID] [--repo R] [--today YYYY-MM-DD]
       pm_session.py last --root <dir> --login L [--repo R]
       pm_session.py lane --root <vault> --worktree <dir> --repo R --lane K --title T --next T [--branch B]
                          [--prs '#12,#13'] [--due YYYY-MM-DD] [--close]
- with --bead: the note goes on that bead; without: on `session @L <today>[ · R]` (kind:session, due
  today; repo:R with --repo, root = the vault), created once a day, closing the older ones of that scope.
- home --repo-root <dir>: where this repo's session diary goes. Prints `SESSION_HOME=beads vault=<v>
  repo=<r>` when $POLARIS_VAULT, or the `_polaris` beside the repo's main checkout, is a vault whose
  config.yml carries `pm: beads`; else `SESSION_HOME=file` (the repo keeps its session-log file).
- main --repo-root <dir>: the main checkout of the repo holding <dir> (git common dir's parent).
- home resolves a clone of the vault (config.yml `pm: beads`, no .beads database) through vault_root:
  $POLARIS_VAULT, the main checkout when it holds a database, the one-line ~/.polaris/vault, else exit 2.
  Writes (note, lane, the lane lock) never land in such a clone (decision 2026-12-20).
- noted: exit 0 when today's session note has exactly title T (checkpoint.sh verify); retire-cockpit
  deletes a beads vault's stale state/current.md (5B.live), never through a symlink.
- last: prints the newest note of L's latest session bead of that scope (nothing when there is none).
Prints the id of the bead noted. Exit 0 ok, 1 bd failed, 2 usage.

A repo whose `_polaris/config.yml` says `lanes: scope-issue` (owner 2026-12-20, pm-pannelli 2.0.0) keeps
no bead at all: `home` answers SESSION_HOME=file (the session log is Markdown in the repo) and `lane`
needs --issue N --login L --done T --data T --left T. It writes the lane's row `_polaris/lanes/<lane>.md`
(the session rake lands it on main), refuses (exit 2, nothing written) without the day's session log,
with uncommitted or unpushed code, or with a --data path not committed; `--close` posts the handoff on
the scope issue and deletes the row. `touch_row` is the PreCompact refresh of that row, never committed.
"""
import argparse
import datetime as dt
import fcntl
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

LABEL = "kind:session"
BEADS_MARK = r"^pm:\s*beads\s*(#.*)?$"  # the vault marker, as pm_mode.py reads it


class BdError(Exception):
    pass


class Refused(ValueError):
    pass


LANES_ISSUE = r"^lanes:\s*scope-issue\s*(#.*)?$"  # the product repo's _polaris/config.yml, read as a line
TRACKER = r"^\s+github_repo:\s*([\w.-]+/[\w.-]+)"


def _git_out(path: str, *args) -> str:
    r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=30)
    return r.stdout.strip() if r.returncode == 0 else ""


def scope_tracker(path: str) -> str:
    """owner/repo when the repo at `path` keeps its lanes on the scope issue, else ''."""
    top = _git_out(path, "rev-parse", "--show-toplevel")
    cfg = Path(top, "_polaris", "config.yml") if top else None
    text = cfg.read_text(errors="replace") if cfg and cfg.is_file() else ""
    if not re.search(LANES_ISSUE, text, re.M):
        return ""
    found = re.search(TRACKER, text, re.M)
    if not found:
        raise ValueError(f"{cfg} says lanes: scope-issue without tracker.github_repo")
    return found.group(1)


def _outside_polaris(lines: str) -> list:
    return [p for p in lines.splitlines() if p and not p.startswith("_polaris/")]


def session_diary(top: str, login: str) -> str:
    """This session's diary (one file per session, 2026-12-21), else the newest written today, repo-relative."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import session_log
    rel = f"_polaris/team/{login}/sessions"
    folder = Path(top, rel)
    sid = os.environ.get("POLARIS_SID") or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""
    mine = session_log.path_for(folder, login, sid)
    today = dt.date.today().isoformat()
    found = mine if mine.is_file() else next((p for p in session_log.ordered(folder)
                                              if p.name.startswith(today)), None)
    if found is None:
        raise Refused(f"no session log {rel}/{mine.name}: write today's entry first (end step 2)")
    return f"{rel}/{found.name}"


def scope_lane(a, tracker: str) -> str:
    """The lane on the scope issue and its row on main: refusals first, then one write."""
    for flag in ("issue", "login", "done", "data", "left"):
        if not (getattr(a, flag) or "").strip():
            raise Refused(f"this repo keeps its lanes on the scope issue: --{flag} is required "
                          "(write 'none' when there is nothing)")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", a.login):
        raise Refused("--login takes the GitHub login (letters, digits, dashes)")
    issue = a.issue.lstrip("#")
    if not issue.isdigit():
        raise Refused("--issue takes the scope issue number")
    top, head, branch = worktree_proof(a.root, a.worktree, a.repo)
    for entry in (e.strip() for e in a.data.split(",")):
        ref = entry.split()[0] if entry else ""
        if ref in ("", "none") or re.match(r"https?://", ref):
            continue
        if subprocess.run(["git", "-C", top, "cat-file", "-e", f"HEAD:{ref}"],
                          capture_output=True, timeout=30).returncode:
            raise Refused(f"--data {ref} is not committed at HEAD: lane data lives in a committed file "
                          f"under _polaris/lanes/{a.lane}/, never only in a transcript")
    log = session_diary(top, a.login)
    status = subprocess.run(["git", "-C", top, "status", "--porcelain", "-z", "-uall", "--no-renames"],
                            capture_output=True, text=True, timeout=30).stdout  # -z: paths unquoted
    dirty = _outside_polaris("\n".join(e[3:] for e in status.split("\0") if len(e) > 3))
    if dirty:
        raise Refused(f"uncommitted code: {', '.join(dirty)}: commit it (a WIP commit is fine) and push")
    unpushed = unpushed_code(top, branch, tracker)
    if unpushed:
        raise Refused(f"lane branch {branch} not pushed ({', '.join(sorted(set(unpushed)))}): "
                      "git push -u origin HEAD, so no work stays only on this machine")
    row = Path(top, "_polaris", "lanes", f"{a.lane}.md")
    prs = a.prs.strip() or "none"
    if a.close:
        body = "\n".join([f"<!-- polaris-lane {a.lane} -->", f"**Lane `{a.lane}` closed** — {a.title}",
                          f"Branch: {branch} @ `{head[:12]}` · PRs: {prs}", f"done: {a.done}",
                          f"data: {a.data}", f"left: {a.left}", f"next: {getattr(a, 'next')}",
                          f"log: {log}"])
        r = subprocess.run(["gh", "issue", "comment", issue, "--repo", tracker, "--body-file", "-"],
                           input=body, capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise BdError(f"gh issue comment {tracker}#{issue}: {(r.stderr or r.stdout).strip()}")
        row.unlink(missing_ok=True)
        return f"lane {a.lane} closed: handoff on {tracker}#{issue}, row {row.relative_to(top)} removed"
    row.parent.mkdir(parents=True, exist_ok=True)
    row.write_text("\n".join([
        f"# Lane {a.lane} — {a.title}", "", f"scope: {tracker}#{issue}", f"branch: {branch}",
        f"pr: {prs}", f"head: {head[:12]}", f"updated: {dt.datetime.now():%Y-%m-%d %H:%M}",
        "checkpoint: end", f"why: {a.title}", f"done: {a.done}", f"stopped: {a.left}",
        f"next: {getattr(a, 'next')}", f"data: {a.data}", f"log: {log}", ""]))
    return f"lane {a.lane}: row {row.relative_to(top)} written (commit it with the log; the rake lands both)"


def unpushed_code(top: str, branch: str, tracker: str) -> list[str]:
    """Code paths of commits no remote branch holds. Not `@{u}..HEAD`: the upstream may be main
    (`checkout -b x origin/main`) or gone (GitHub deletes a merged branch). A squash-merged branch
    whose PR head holds every such commit is pushed too."""
    files = lambda sha: _outside_polaris(_git_out(top, "-c", "core.quotePath=false", "show",
                                                  "--format=", "--name-only", sha))
    shas = [s for s in _git_out(top, "rev-list", "HEAD", "--not", "--remotes").split() if files(s)]
    if not shas:
        return []
    r = subprocess.run(["gh", "pr", "list", "--repo", tracker, "--head", branch, "--state", "merged",
                        "--json", "headRefOid", "--jq", ".[].headRefOid"],
                       capture_output=True, text=True, timeout=60) if shutil.which("gh") else None
    for oid in r.stdout.split() if r and r.returncode == 0 else []:
        if subprocess.run(["git", "-C", top, "merge-base", "--is-ancestor", shas[0], oid],
                          capture_output=True, timeout=30).returncode == 0:
            return []
    return sorted({f for s in shas for f in files(s)})


def touch_row(path: str) -> bool:
    """PreCompact on a scope-issue repo: refresh the head of this branch's row; never commit, no bead."""
    if not scope_tracker(path):
        return False
    top = _git_out(path, "rev-parse", "--show-toplevel")
    branch = _git_out(top, "rev-parse", "--abbrev-ref", "HEAD")
    head = _git_out(top, "rev-parse", "HEAD")
    for row in sorted(Path(top, "_polaris", "lanes").glob("*.md")):
        text = row.read_text()
        if re.search(rf"^branch: {re.escape(branch)}$", text, re.M):
            for key, value in (("head", head[:12]), ("updated", f"{dt.datetime.now():%Y-%m-%d %H:%M}"),
                               ("checkpoint", "precompact")):
                text = re.sub(rf"^{key}: .*$", f"{key}: {value}", text, count=1, flags=re.M)
            row.write_text(text)
    return True


def bound_lane(root: str, session_id: str, cwd: str):
    """(bead id, metadata) of the open kind:lane bead bound to this agent session whose worktree holds
    cwd, else None; more than one raises ValueError. The one rule PreCompact and the Stop hook share."""
    cwd = os.path.realpath(cwd)
    hits = []
    for row in json.loads(bd(root, "list", "--label", "kind:lane", "-n", "0", "--json") or "[]") or []:
        meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        top = meta.get("worktree")
        if (row.get("status") != "closed" and session_id and meta.get("session_id") == session_id
                and top and os.path.commonpath([cwd, top]) == top):
            hits.append((row["id"], meta))
    if len(hits) > 1:
        raise ValueError("ambiguous session lanes")
    return hits[0] if hits else None


def bd(root: str, *args) -> str:
    exe = shutil.which("bd")
    if not exe:
        raise BdError("bd (Beads) not installed")
    r = subprocess.run([exe, *args], cwd=root, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise BdError(r.stderr.strip() or f"bd {args[0]} failed")
    return r.stdout


SEP = " · "


def in_scope(title: str, login: str, repo) -> bool:
    if not title.startswith(f"session @{login} "):
        return False
    return title.endswith(f"{SEP}{repo}") if repo else SEP not in title


def session_bead(root: str, login: str, today: str, repo=None) -> str:
    title = f"session @{login} {today}" + (f"{SEP}{repo}" if repo else "")
    rows = json.loads(bd(root, "list", "--label", LABEL, "--status", "open", "--json") or "[]")
    mine = [r for r in rows if in_scope(r.get("title", ""), login, repo)]
    for row in mine:
        if row["title"] == title:
            return row["id"]
    labels = LABEL + (f",repo:{repo}" if repo else "")
    created = json.loads(bd(root, "create", title, "--due", today, "-l", labels, "-p", "4", "--json"))
    for row in mine:
        bd(root, "close", row["id"], "-r", f"session day ended ({today} opened)")
    return created["id"]


def last_note(root: str, login: str, repo=None) -> str:
    rows = json.loads(bd(root, "list", "--label", LABEL, "--all", "--json") or "[]")
    mine = [r for r in rows if in_scope(r.get("title", ""), login, repo)]
    if not mine:
        return ""
    latest = max(mine, key=lambda r: r["title"])
    shown = json.loads(bd(root, "show", latest["id"], "--json"))[0]
    lines = [l for l in (shown.get("notes") or "").splitlines() if l.strip()]
    return f"{latest['id']}: {lines[-1]}" if lines else ""


def _sources(root):
    source = Path(root, "scripts", "pm_view_sources.py")
    spec = importlib.util.spec_from_file_location("polaris_pm_view_sources", source)
    if not spec or not spec.loader:
        raise ValueError("missing vault source reader")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def live_pr_states(root: str, repo: str, prs: list[str]) -> dict:
    try:
        return _sources(root).pr_states(repo, prs)
    except (AttributeError, OSError, ValueError):
        return {ref: "UNKNOWN" for ref in prs}


def repo_maps_to_worktree(root: str, repo: str, top: str) -> bool:
    try:
        resolved = _sources(root).repo_path(repo)
        if not resolved:
            return False
        common = subprocess.check_output(
            ["git", "-C", top, "rev-parse", "--path-format=absolute", "--git-common-dir"],
            text=True, stderr=subprocess.PIPE, timeout=30)
        return Path(common.strip()).resolve() == (Path(resolved) / ".git").resolve()
    except (AttributeError, OSError, ValueError, subprocess.CalledProcessError):
        return False


def worktree_proof(root: str, path: str, repo: str) -> tuple:
    """Return the caller's real worktree and HEAD, refusing a lane under the wrong repository."""
    def git(*args):
        r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            raise BdError((r.stderr or r.stdout).strip() or f"git {' '.join(args)} failed")
        return r.stdout.strip()

    top = str(Path(git("rev-parse", "--show-toplevel")).resolve())
    head = git("rev-parse", "HEAD")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    remote_run = subprocess.run(["git", "-C", path, "remote", "get-url", "origin"],
                                capture_output=True, text=True, timeout=30)
    remote = remote_run.stdout.strip() if remote_run.returncode == 0 else ""
    actual = Path(remote.rstrip("/")).name.removesuffix(".git") if remote else ""
    actual = re.sub(r"[^a-z0-9]+", "-", actual.lower()).strip("-")
    mapped = repo_maps_to_worktree(root, repo, top)
    local = re.sub(r"[^a-z0-9]+", "-", Path(top).name.lower()).strip("-")
    if repo != actual and not mapped and not (not remote and repo == local):
        raise BdError(f"--repo {repo} does not match worktree repo {actual or local}")
    return top, head, branch


def _lane_upsert(root: str, repo: str, lane: str, title: str, next_step: str, branch: str = "",
                 prs=None, close: bool = False, due=None, worktree: str = "", head: str = "",
                 session_id=None) -> str:
    prs = list(prs or [])
    rows = json.loads(bd(root, "list", "--label", "kind:lane", "--all", "-n", "0", "--json") or "[]")
    def matches(row):
        metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        if metadata.get("repo") == repo and metadata.get("lane") == lane:
            return True
        labels = set(row.get("labels") or [])
        repo_labels = {label for label in labels if label.startswith("repo:")}
        return (f"lane:{lane}" in labels and
                (f"repo:{repo}" in labels or (repo == "polaris-os" and not repo_labels)))

    exact = [r for r in rows if matches(r)]
    if not exact and worktree:
        same_checkout = []
        for row in rows:
            metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
            labels = row.get("labels") or []
            row_lane = metadata.get("lane") or next((x[5:] for x in labels if x.startswith("lane:")), "")
            row_repo = metadata.get("repo") or next((x[5:] for x in labels if x.startswith("repo:")), "")
            if row_lane == lane and row_repo and repo_maps_to_worktree(root, row_repo, worktree):
                same_checkout.append(row)
        if len(same_checkout) > 1:
            raise BdError(f"{len(same_checkout)} lanes match checkout/key {worktree}/{lane}")
        exact = same_checkout
    opened = [r for r in exact if r.get("status") != "closed"]
    if len(opened) > 1:
        raise BdError(f"{len(opened)} open lanes match {repo}/{lane}; resolve the duplicate first")
    if not opened and exact:
        if close:
            return f"{exact[-1]['id']}: already closed"
        raise BdError(f"lane {repo}/{lane} is already closed; use a new lane key for new work")

    if opened:
        bead_id = opened[0]["id"]
        old = opened[0].get("metadata") if isinstance(opened[0].get("metadata"), dict) else {}
        old_repo = old.get("repo") or next((label[5:] for label in opened[0].get("labels") or []
                                             if label.startswith("repo:")), "")
        repo = old_repo or repo
        prs = list(dict.fromkeys((old.get("prs") or []) + prs))
        metadata = {**old, "lane": lane, "repo": repo, "branch": branch or old.get("branch", ""),
                    "prs": prs, "next": next_step}
        if worktree:
            metadata.update({"worktree": worktree, "head": head})
        if session_id:
            metadata["session_id"] = session_id
        args = ["update", bead_id, "--title", f"lane · {title}", "--metadata", json.dumps(metadata),
                "--add-label", "kind:lane", "--add-label", f"repo:{repo}",
                "--add-label", f"lane:{lane}"]
        if due:
            args += ["--due", due]
        bd(root, *args)
    else:
        metadata = {"lane": lane, "repo": repo, "branch": branch, "prs": prs, "next": next_step}
        if worktree:
            metadata.update({"worktree": worktree, "head": head})
        if session_id:
            metadata["session_id"] = session_id
        args = ["create", f"lane · {title}", "-l", f"kind:lane,repo:{repo},lane:{lane}",
                "-p", "2", "--metadata", json.dumps(metadata), "--json"]
        if due:
            args += ["--due", due]
        bead_id = json.loads(bd(root, *args))["id"]

    if not close:
        return f"{bead_id}: upserted"
    states = live_pr_states(root, repo, prs)
    if prs and all(states.get(ref) == "MERGED" for ref in prs):
        bd(root, "close", bead_id, "-r", "all referenced PRs are merged")
        return f"{bead_id}: closed (all PRs merged)"
    truth = ", ".join(f"{ref}={states.get(ref, 'UNKNOWN')}" for ref in prs) or "no PRs"
    return f"{bead_id}: kept open ({truth})"


def lane_upsert(root: str, repo: str, lane: str, title: str, next_step: str, branch: str = "",
                prs=None, close: bool = False, due=None, worktree: str = "", head: str = "",
                session_id=None) -> str:
    """Upsert one lane while serializing its list/create/update transaction in a local Beads vault."""
    lock_dir = Path(root).resolve() / ".beads"
    if not has_db(root):  # Unit backends have no shared transaction; a clone's .beads is never the lock home.
        return _lane_upsert(root, repo, lane, title, next_step, branch, prs, close, due,
                            worktree, head, session_id)
    with (lock_dir / "pm-lane.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _lane_upsert(root, repo, lane, title, next_step, branch, prs, close, due,
                            worktree, head, session_id)


class VaultNotFound(Exception):
    pass


VAULT_CONFIG = (".polaris", "vault")  # under $HOME: one line, the vault's path


def has_db(path) -> bool:
    """A Beads database lives here: .beads/metadata.json plus the untracked dolt store (or a dolt
    server). A clone or worktree only carries the tracked files (.beads/formulas), never the store."""
    beads = Path(path, ".beads") if path else None
    if not beads or not (beads / "metadata.json").is_file():
        return False
    if (beads / "embeddeddolt").is_dir() or (beads / "dolt").is_dir():
        return True
    try:
        return json.loads((beads / "metadata.json").read_text()).get("dolt_mode") == "server"
    except (OSError, ValueError, AttributeError):
        return False


def _marked(path) -> bool:
    cfg = Path(path, "config.yml")
    return cfg.is_file() and bool(re.search(BEADS_MARK, cfg.read_text(encoding="utf-8", errors="replace"), re.M))


def is_vault(path) -> bool:
    return has_db(path) and _marked(path)


def main_checkout(path):
    """The main checkout of the repo holding `path` (the git common dir's parent), else None."""
    if not path:
        return None
    common = _git_out(str(path), "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).resolve().parent if common else None


def vault_root(path=None) -> Path:
    """The one Beads vault every session writes to (decision 2026-12-20), in this order:
    $POLARIS_VAULT; the main checkout of `path` when it holds a Beads database; the one-line
    ~/.polaris/vault. Never the caller's worktree: a clone without a database is not a vault."""
    env = os.environ.get("POLARIS_VAULT", "").strip()
    if env:
        if not Path(env).is_dir():
            raise VaultNotFound(f"POLARIS_VAULT={env} is not a directory")
        return Path(env).resolve()
    main = main_checkout(path)
    if main and is_vault(main):
        return main
    cfg = Path.home().joinpath(*VAULT_CONFIG)
    line = cfg.read_text(errors="replace").strip().splitlines()[0].strip() if cfg.is_file() and cfg.read_text().strip() else ""
    if line:
        if not is_vault(line):
            raise VaultNotFound(f"{cfg} names {line}, which is not a Beads vault")
        return Path(line).resolve()
    raise VaultNotFound(f"no Beads vault: set POLARIS_VAULT or write the vault's path in {cfg}")


def home(repo_root: str) -> str:
    """Where this repo's session diary goes. A clone of the vault (config.yml `pm: beads`) resolves
    through vault_root and raises VaultNotFound rather than write into itself; a product repo keeps
    its rule: $POLARIS_VAULT or the Beads vault `_polaris` beside its main checkout, else a file."""
    if scope_tracker(repo_root):  # the session log is Markdown in the repo, raked to main (owner 2026-12-20)
        return "SESSION_HOME=file"
    main = main_checkout(repo_root) or Path(repo_root).resolve()
    if _marked(main):
        v = vault_root(repo_root)
    else:
        env = os.environ.get("POLARIS_VAULT", "").strip()
        v = Path(env or main.parent / "_polaris").resolve()
        if v == main or not _marked(v):
            return "SESSION_HOME=file"
    url = _git_out(repo_root, "remote", "get-url", "origin")
    name = (url.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git") if url else main.name)
    name = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return f"SESSION_HOME=beads vault={v} repo={name}"


def write_root(root: str) -> str:
    """The Beads root to write to: `root` itself when it holds a database or is a plain directory
    (unit backends); the resolved vault when it is a clone of the vault without one."""
    if has_db(root) or not Path(root, ".beads").is_dir():
        return root
    return str(vault_root(root))


def note_title(line: str) -> str:
    """`<title> — Done…` or `session end · <title> — …` → the title, exactly."""
    return line.split(" — ", 1)[0].strip().removeprefix("session end · ").strip()


def noted(root: str, title: str, today: str, login: str, repo=None) -> str:
    """Today's `session @L <day>[ · R]` bead when one of its notes has exactly this title."""
    want = f"session @{login} {today}" + (f"{SEP}{repo}" if repo else "")
    rows = json.loads(bd(root, "list", "--label", LABEL, "--all", "-n", "0", "--json") or "[]")
    for row in (r for r in rows if r.get("title") == want):
        lines = (json.loads(bd(root, "show", row["id"], "--json"))[0].get("notes") or "").splitlines()
        if any(note_title(ln) == title.strip() for ln in lines):
            return row["id"]
    return ""


def retire_cockpit(root: str) -> int:
    """The stored cockpit only misleads in Beads mode (5B.live); never through a symlink."""
    cfg = Path(root, "config.yml")
    if not (cfg.is_file() and re.search(BEADS_MARK, cfg.read_text(errors="replace"), re.M)):
        print(f"pm_session: {root} is not a beads vault (no `pm: beads`): the cockpit stays", file=sys.stderr)
        return 2
    cockpit = Path(root, "state", "current.md")
    if cockpit.parent.is_symlink() or cockpit.is_symlink():
        print(f"pm_session: {cockpit} is behind a symlink, kept", file=sys.stderr)
        return 2
    was = cockpit.exists()
    cockpit.unlink(missing_ok=True)
    print(f"retired {cockpit}: the order is computed by start/scripts/pm_priorities.py" if was else "nothing to retire")
    return 0


def selfcheck() -> int:
    for bad in (["note"], ["note", "--login", "a", "--text", "t", "--today", "domani"]):
        try:
            code = main(bad)
        except SystemExit as exc:
            code = exc.code
        assert code == 2, (bad, code)
    print("pm_session selfcheck ok")
    return 0


ARGS = {"note": ("--root", "--login!", "--text!", "--bead", "--repo", "--today"),
        "last": ("--root", "--login!", "--repo"), "home": ("--repo-root",), "main": ("--repo-root",),
        "noted": ("--root", "--title!", "--login!", "--repo", "--today"), "retire-cockpit": ("--root",)}


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="pm_session.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    defaults = {"--root": ".", "--repo-root": ".", "--today": dt.date.today().isoformat()}
    for cmd, flags in ARGS.items():
        p = sub.add_parser(cmd)
        for flag in flags:
            name = flag.rstrip("!")
            p.add_argument(name, required=flag.endswith("!"), default=defaults.get(name))
    lane = sub.add_parser("lane")
    for flag in ("root", "repo", "lane", "title", "next"):
        lane.add_argument(f"--{flag}", required=flag != "root", default="." if flag == "root" else None)
    lane.add_argument("--branch", default="")
    lane.add_argument("--prs", default="")
    lane.add_argument("--due")
    lane.add_argument("--worktree", default=".")
    lane.add_argument("--close", action="store_true")
    for flag in ("issue", "login", "done", "data", "left"):
        lane.add_argument(f"--{flag}", default="", help="lanes: scope-issue repos (see the docstring)")
    lane.add_argument("--no-session-bind", action="store_true",
                      help="update recovery metadata without binding the current agent session")
    return ap


def _bd_step(fn, a) -> int:
    try:
        a.root = write_root(a.root)
        out = fn(a)
    except Refused as exc:
        print(f"pm_session: refused: {exc}", file=sys.stderr)
        return 2
    except VaultNotFound as exc:
        print(f"pm_session: {exc}", file=sys.stderr)
        return 2
    except (BdError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"pm_session: {exc}", file=sys.stderr)
        return 1
    print(out[0])
    return out[1]


def _noted(a) -> tuple:
    bead = noted(a.root, a.title, a.today, a.login, a.repo)
    return (f"session note: {bead}" if bead else f"no session note today titled '{a.title}'"), 0 if bead else 1


def _note(a) -> tuple:
    bead = a.bead or session_bead(a.root, a.login, a.today, a.repo)
    bd(a.root, "note", bead, a.text)
    return bead, 0


def _lane(a) -> tuple:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", a.repo or "") or not re.fullmatch(
            r"[a-z0-9][a-z0-9._-]*", a.lane or ""):
        raise ValueError("--repo and --lane must be lowercase slugs")
    prs = [ref for ref in re.split(r"[,\s]+", a.prs.strip()) if ref]
    if any(not re.fullmatch(r"#[1-9]\d*", ref) for ref in prs):
        raise ValueError("--prs accepts comma-separated #N references from --repo")
    if a.due:
        dt.date.fromisoformat(a.due)
    tracker = scope_tracker(a.worktree)
    if tracker:
        return scope_lane(a, tracker), 0
    session = (os.getenv("POLARIS_SID") or os.getenv("CLAUDE_CODE_SESSION_ID")
               or os.getenv("CODEX_THREAD_ID"))
    if a.no_session_bind:
        session = None
    elif not session:
        raise ValueError("session identity missing; set POLARIS_SID or use --no-session-bind for recovery")
    worktree, head, branch = worktree_proof(a.root, a.worktree, a.repo)
    if a.branch and a.branch != branch:
        raise ValueError(f"--branch {a.branch} does not match worktree branch {branch}")
    return lane_upsert(a.root, a.repo, a.lane, a.title, getattr(a, "next"), branch, prs,
                       a.close, a.due, worktree, head, session), 0


def main(argv=None) -> int:
    if argv is None and sys.argv[1:] == ["--selfcheck"]:
        return selfcheck()
    a = _parser().parse_args(argv)
    if a.cmd == "main":
        found = main_checkout(a.repo_root)
        print(found or "", end="\n" if found else "")
        return 0 if found else 1
    if a.cmd == "home":
        try:
            print(home(a.repo_root))
        except VaultNotFound as exc:
            print(f"pm_session: {exc}", file=sys.stderr)
            return 2
        return 0
    if a.cmd == "retire-cockpit":
        return retire_cockpit(a.root)
    if a.cmd == "note":
        try:
            dt.date.fromisoformat(a.today)
        except ValueError:
            print("pm_session: --today must be YYYY-MM-DD", file=sys.stderr)
            return 2
    steps = {"noted": _noted, "note": _note, "lane": _lane,
             "last": lambda x: (last_note(x.root, x.login, x.repo), 0)}
    return _bd_step(steps[a.cmd], a)

if __name__ == "__main__":
    sys.exit(main())
