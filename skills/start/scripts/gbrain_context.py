#!/usr/bin/env python3
"""Session-start context from gbrain: the repo's cards, then the founder's calls of the last 48 hours.

    gbrain_context.py [--entities "A,B"] [--repo-root DIR] [--budget 1500] [--days 2]

Calls gbrain's native `context_pack {entities, budget_tokens}` (gbrain 0.60.785.0, MCP tool
`context_pack`: «Call at session start and after compaction») with the session-start key, a read-only
token bound to member nic that reads ceo, kb, polaris and azienda and NOT clienti: context_pack has no
source filter on what it pulls in, so the credential is the fence (polaris-os ADR 0003; hermes-agent-os
plan 2026-11-29 §2c, Fase 4). Entities: --entities, else the ones mapped to the repository in play
(origin remote name), else that name. Prints gbrain's `text` block, or one line
`UNKNOWN gbrain: <reason>` — never silence, never a non-zero exit: the brief must not wait on the brain.

Then the calls: gbrain's native `list_pages {source_id: kb, slug_prefix: human/calls/, where: {date: [...]}}`
(MCP tool description: «List pages by type, slug_prefix, frontmatter where»; «a list matches any»). The
filter is the call's own frontmatter `date` (today and the --days before it), not `updated_at`, which a
re-sync advances (`gbrain extract --help`: «--since DATE filters on updated_at … NOT the content's
authored/effective date»); `get_recent_salience` and `list_pages sort=updated_desc` rank by that touch time.
gbrain stores a YAML date as ISO midnight, a quoted one as written: both forms are asked. One line per call,
newest first, at most MAX_CALLS: date, title, `kb:<slug>`. Title only, never the body: a call summary
can name customers. `UNKNOWN gbrain calls: <reason>` when the listing fails; the cards still print.

Environment: POLARIS_GBRAIN_URL (default https://brain.badcoders.ai/mcp), POLARIS_GBRAIN_KEY_FILE
(default ~/.config/polaris/gbrain-session-start.key, 0600, never printed), POLARIS_GBRAIN_TIMEOUT (s, 8),
POLARIS_GBRAIN_CONFIG (default ~/.config/polaris/gbrain.json: key_file, url, repo_entities).
Stdlib only.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_URL = "https://brain.badcoders.ai/mcp"
DEFAULT_KEY = "~/.config/polaris/gbrain-session-start.key"
# Per-user settings, JSON, optional: {"key_file": "<path>", "url": "<mcp url>",
# "repo_entities": {"<origin repo name>": "<card>,<card>"}}. A repo not listed falls back to its own
# name, which gbrain resolves or reports as found:false. POLARIS_GBRAIN_CONFIG moves the file.
DEFAULT_CONFIG = "~/.config/polaris/gbrain.json"
# Cloudflare in front of the brain refuses Python's default User-Agent.
USER_AGENT = "curl/8.7.1"
CALLS_SOURCE, CALLS_PREFIX, MAX_CALLS = "kb", "human/calls/", 10


def user_config() -> dict:
    path = Path(os.path.expanduser(os.environ.get("POLARIS_GBRAIN_CONFIG") or DEFAULT_CONFIG))
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def repo_entities(root: Path) -> str:
    r = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"],
                       capture_output=True, text=True, timeout=10)
    url = r.stdout.strip() if r.returncode == 0 else ""
    name = re.sub(r"\.git$", "", url.rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1]) or root.resolve().name
    mapped = user_config().get("repo_entities")
    mapped = {k.lower(): v for k, v in mapped.items()} if isinstance(mapped, dict) else {}
    return mapped.get(name.lower(), name)


def mcp_tool(url: str, key: str, name: str, arguments: dict, timeout: float):
    """One MCP tools/call; returns the tool's JSON answer, or raises ValueError naming gbrain's code."""
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    req = urllib.request.Request(url, data=json.dumps(call).encode(), headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream", "User-Agent": USER_AGENT})
    raw = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
    datas = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")]
    msg = json.loads(datas[-1] if datas else raw)
    if "error" in msg:
        raise ValueError(f"mcp error {msg['error'].get('code')}")
    result = msg.get("result") or {}
    text = "".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
    # A listing may append «[gbrain notice …]» blocks after its JSON: decode the JSON value only.
    try:
        answer = json.JSONDecoder().raw_decode(text.lstrip())[0]
    except ValueError:
        answer = None
    if result.get("isError") or answer is None:
        code = answer.get("code") if isinstance(answer, dict) else None
        raise ValueError(f"gbrain refused {name} ({code or 'unexpected answer'})")
    return answer


def context_pack(url: str, key: str, entities: str, budget: int, timeout: float) -> str:
    pack = mcp_tool(url, key, "context_pack", {"entities": entities, "budget_tokens": budget}, timeout)
    if not isinstance(pack, dict) or "text" not in pack:
        raise ValueError("gbrain refused context_pack (unexpected answer)")
    return pack["text"]


def recent_calls(url: str, key: str, days: int, timeout: float) -> list:
    """The calls whose frontmatter date is today or one of the `days` before it, newest first."""
    today = datetime.date.today()
    dates = [(today - datetime.timedelta(days=back)).isoformat() for back in range(days + 1)]
    rows = mcp_tool(url, key, "list_pages", {
        "source_id": CALLS_SOURCE, "slug_prefix": CALLS_PREFIX, "sort": "slug", "limit": 100,
        "where": {"date": dates + [d + "T00:00:00.000Z" for d in dates]}}, timeout)
    if not isinstance(rows, list):
        raise ValueError("gbrain refused list_pages (unexpected answer)")
    return sorted((r for r in rows if isinstance(r, dict) and r.get("slug")), key=lambda r: r["slug"], reverse=True)


def print_calls(rows: list, days: int) -> None:
    window = f"last {24 * days}h"
    if not rows:
        print(f"Calls ({window}, gbrain kb): none")
        return
    print(f"Calls ({window}, gbrain kb):")
    for r in rows[:MAX_CALLS]:
        leaf = r["slug"].rsplit("/", 1)[-1]
        day = leaf[:10] if re.match(r"\d{4}-\d{2}-\d{2}", leaf) else "????-??-??"
        print(f"- {day} {r.get('title') or leaf} — kb:{r['slug']}")
    if len(rows) > MAX_CALLS:
        print(f"- … {len(rows) - MAX_CALLS} more: list_pages source_id=kb slug_prefix={CALLS_PREFIX}")


def selfcheck() -> int:
    """The offline branches: no key → UNKNOWN naming the file; a closed port → UNKNOWN; exit 0 both."""
    import contextlib
    import io
    import socket
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        missing = Path(tmp) / "absent.key"
        os.environ["POLARIS_GBRAIN_KEY_FILE"] = str(missing)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert main(["--entities", "Polaris"]) == 0
        assert out.getvalue().startswith("UNKNOWN gbrain") and str(missing) in out.getvalue()
        key = Path(tmp) / "k"
        key.write_text("k" * 30)
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        os.environ.update(POLARIS_GBRAIN_KEY_FILE=str(key), POLARIS_GBRAIN_URL=f"http://127.0.0.1:{port}/mcp")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert main(["--entities", "Polaris"]) == 0
        assert out.getvalue().startswith("UNKNOWN gbrain") and "k" * 30 not in out.getvalue()
    print("gbrain_context selfcheck ok")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--selfcheck", action="store_true", help="prove the offline branches and exit")
    ap.add_argument("--entities", help="comma-separated names or slugs (max 8)")
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--budget", type=int, default=1500)
    ap.add_argument("--days", type=int, default=2, help="calls dated today and this many days before")
    a = ap.parse_args(argv)
    if a.selfcheck:
        return selfcheck()
    entities = a.entities or repo_entities(a.repo_root)
    key_file = Path(os.path.expanduser(
        os.environ.get("POLARIS_GBRAIN_KEY_FILE") or user_config().get("key_file") or DEFAULT_KEY))
    try:
        key = key_file.read_text().strip()
    except OSError as exc:
        print(f"UNKNOWN gbrain: session-start key unreadable at {key_file} ({type(exc).__name__})")
        return 0
    if not key:
        print(f"UNKNOWN gbrain: session-start key empty at {key_file}")
        return 0
    url = os.environ.get("POLARIS_GBRAIN_URL") or user_config().get("url") or DEFAULT_URL
    timeout = float(os.environ.get("POLARIS_GBRAIN_TIMEOUT") or 8)
    deadline = time.monotonic() + timeout  # one budget for both calls: the brief waits at most `timeout`
    try:
        text = context_pack(url, key, entities, a.budget, timeout)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        print(f"UNKNOWN gbrain: {type(exc).__name__}: {str(exc).replace(key, '<key>')[:200]}")
        return 0  # the brain is down or refuses this key: asking it again only doubles the wait
    if not text.strip():
        print(f"gbrain context ({entities}): no card found")
    else:
        print(f"gbrain context ({entities}):")
        print(text.rstrip())
    left = deadline - time.monotonic()
    try:
        if left < 0.5:
            raise TimeoutError(f"no time left of {timeout:g}s")
        print_calls(recent_calls(url, key, a.days, left), a.days)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        print(f"UNKNOWN gbrain calls: {type(exc).__name__}: {str(exc).replace(key, '<key>')[:200]}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
