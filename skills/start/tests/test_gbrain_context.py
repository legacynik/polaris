"""Behaviour tests for start/scripts/gbrain_context.py: the session-start context block from gbrain's
context_pack (ADR 0003), called with a key that cannot read customer memory. gbrain answers → its block is
printed; gbrain unreachable or the key missing → one `UNKNOWN gbrain` line with the reason, never silence,
never a failing exit (the brief must not block on the brain). Below the cards: the founder's calls of the last
48 hours (gbrain `list_pages` on source kb, prefix human/calls/, by the call's frontmatter date), one line each."""
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "gbrain_context.py"


class _Brain(BaseHTTPRequestHandler):
    """A stand-in gbrain MCP endpoint over SSE. context_pack echoes the entities it was asked; list_pages
    answers with `calls` (the rows a kb listing returns) or, when `refuse_list` is set, a tool error.
    Every tools/call is recorded in `seen` as (name, arguments)."""
    calls: list = []
    refuse_list = False
    seen: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        name, args = body["params"]["name"], body["params"]["arguments"]
        type(self).seen.append((name, args))
        if name == "context_pack":
            ents = args["entities"]
            result = {"content": [{"type": "text", "text": json.dumps(
                {"entities": ents.split(","), "text": "## Standing entities\n- card for " + ents})}]}
        elif type(self).refuse_list:
            result = {"isError": True, "content": [{"type": "text", "text": json.dumps({"code": "permission_denied"})}]}
        else:
            result = {"content": [{"type": "text", "text": json.dumps(type(self).calls)}]}
        msg = {"jsonrpc": "2.0", "id": body["id"], "result": result}
        out = ("event: message\ndata: " + json.dumps(msg) + "\n\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def call_row(day: date, hhmm: str, title: str) -> dict:
    slug = f"human/calls/{day.isoformat()}-{hhmm}-{title.lower().replace(' ', '-')}"
    return {"slug": slug, "source_id": "kb", "type": "meeting-transcript", "title": title,
            "updated_at": "2026-01-01T00:00:00.000Z"}


def run(args, env_extra):
    env = {"PATH": "/usr/bin:/bin", "HOME": env_extra.pop("HOME")}
    env.update(env_extra)
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)


class GbrainContext(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)
        self.key = self.home / "session.key"
        self.key.write_text("k" * 40 + "\n")
        _Brain.calls, _Brain.refuse_list, _Brain.seen = [], False, []

    def serve(self):
        srv = HTTPServer(("127.0.0.1", 0), _Brain)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}/mcp"

    def test_reachable_brain_prints_its_context_block(self):
        r = run(["--entities", "Polaris,Beads"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(),
                                                   "POLARIS_GBRAIN_KEY_FILE": str(self.key)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- card for Polaris,Beads", r.stdout)
        self.assertNotIn("UNKNOWN", r.stdout)

    def test_unreachable_brain_prints_unknown_and_exits_zero(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        r = run(["--entities", "Polaris"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": f"http://127.0.0.1:{port}/mcp",
                                            "POLARIS_GBRAIN_KEY_FILE": str(self.key)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("UNKNOWN gbrain"), r.stdout)

    def test_missing_key_prints_unknown_with_the_reason(self):
        missing = self.home / "absent.key"
        r = run(["--entities", "Polaris"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(),
                                            "POLARIS_GBRAIN_KEY_FILE": str(missing)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("UNKNOWN gbrain"), r.stdout)
        self.assertIn(str(missing), r.stdout)

    def repo_with_origin(self, name):
        repo = self.home / "repo"
        repo.mkdir(exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "remote", "add", "origin", f"https://github.com/example-org/{name}.git"],
                       cwd=repo, check=True)
        return repo

    def config(self, body):
        path = self.home / ".config" / "polaris" / "gbrain.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(body))

    def test_entities_default_to_the_repository_name_without_a_config(self):
        repo = self.repo_with_origin("widget-app")
        r = run(["--repo-root", str(repo)], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(),
                                             "POLARIS_GBRAIN_KEY_FILE": str(self.key)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- card for widget-app", r.stdout)

    def test_entities_come_from_the_repo_map_in_the_user_config(self):
        repo = self.repo_with_origin("Widget-App")
        self.config({"repo_entities": {"widget-app": "Widgets,Team notes"}})
        r = run(["--repo-root", str(repo)], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(),
                                             "POLARIS_GBRAIN_KEY_FILE": str(self.key)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- card for Widgets,Team notes", r.stdout)

    def test_key_file_comes_from_the_user_config_and_the_env_var_wins(self):
        self.config({"key_file": str(self.key)})
        r = run(["--entities", "Polaris"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve()})
        self.assertIn("- card for Polaris", r.stdout)
        absent = self.home / "absent.key"
        r = run(["--entities", "Polaris"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(),
                                            "POLARIS_GBRAIN_KEY_FILE": str(absent)})
        self.assertTrue(r.stdout.startswith("UNKNOWN gbrain"), r.stdout)
        self.assertIn(str(absent), r.stdout)

    def test_default_key_path_is_the_generic_polaris_one(self):
        r = run(["--entities", "Polaris"], {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve()})
        self.assertIn(str(self.home / ".config" / "polaris" / "gbrain-session-start.key"), r.stdout)


    def env(self):
        return {"HOME": str(self.home), "POLARIS_GBRAIN_URL": self.serve(), "POLARIS_GBRAIN_KEY_FILE": str(self.key)}

    def test_recent_calls_print_newest_first_with_date_title_and_link(self):
        today = date.today()
        _Brain.calls = [call_row(today - timedelta(days=1), "1538", "Pricing review"),
                        call_row(today, "0930", "Weekly sync")]
        r = run(["--entities", "Polaris"], self.env())
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if "Weekly sync" in l)
        second = next(i for i, l in enumerate(lines) if "Pricing review" in l)
        self.assertLess(first, second, r.stdout)
        self.assertIn(today.isoformat(), lines[first])
        self.assertIn("kb:human/calls/" + today.isoformat() + "-0930-weekly-sync", lines[first])
        self.assertIn("- card for Polaris", r.stdout)

    def test_calls_are_asked_of_kb_only_by_their_date(self):
        run(["--entities", "Polaris"], self.env())
        listed = [a for n, a in _Brain.seen if n == "list_pages"]
        self.assertEqual(len(listed), 1, _Brain.seen)
        self.assertEqual(listed[0]["source_id"], "kb")
        self.assertEqual(listed[0]["slug_prefix"], "human/calls/")
        dates = " ".join(listed[0]["where"]["date"])
        for back in (0, 1, 2):
            self.assertIn((date.today() - timedelta(days=back)).isoformat(), dates)
        self.assertNotIn((date.today() - timedelta(days=3)).isoformat(), dates)

    def test_no_recent_call_says_so(self):
        r = run(["--entities", "Polaris"], self.env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"(?im)^calls.*: none")

    def test_refused_listing_keeps_the_cards_and_names_the_calls_unknown(self):
        _Brain.refuse_list = True
        r = run(["--entities", "Polaris"], self.env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- card for Polaris", r.stdout)
        self.assertRegex(r.stdout, r"(?m)^UNKNOWN gbrain calls: .*permission_denied")

    def test_calls_are_capped_and_the_rest_counted(self):
        today = date.today()
        _Brain.calls = [call_row(today, f"{h:02d}00", f"Call {h}") for h in range(15)]
        r = run(["--entities", "Polaris"], self.env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sum(1 for l in r.stdout.splitlines() if "kb:human/calls/" in l), 10, r.stdout)
        self.assertIn("5 more", r.stdout)


if __name__ == "__main__":
    unittest.main()
