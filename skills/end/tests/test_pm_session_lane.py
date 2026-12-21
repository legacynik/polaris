"""The Beads session writer keeps one generated-cockpit lane per unambiguous work key."""
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "scripts" / "pm_session.py"
SPEC = importlib.util.spec_from_file_location("pm_session_lane", MODULE)
pm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pm)


def recorder(rows=()):
    calls = []

    def fake_bd(_root, *args):
        calls.append(args)
        if args[:2] == ("list", "--label"):
            return json.dumps(list(rows))
        if args[0] == "create":
            return json.dumps({"id": "lane-new"})
        return ""

    return fake_bd, calls


def lane(bead_id="lane-1", status="in_progress"):
    return {"id": bead_id, "status": status, "metadata": {"repo": "shop", "lane": "pricing"}}


class LaneUpsert(unittest.TestCase):
    def test_lane_command_refuses_a_missing_session_identity_before_any_write(self):
        fake_bd, calls = recorder()
        args = [
            "lane", "--repo", "shop", "--lane", "pricing", "--title", "Pricing",
            "--next", "ship",
        ]
        with patch.object(pm, "bd", fake_bd), patch.object(pm, "worktree_proof") as proof, \
                patch.dict(os.environ, {"POLARIS_SID": "", "CLAUDE_CODE_SESSION_ID": "",
                                        "CODEX_THREAD_ID": ""}, clear=False), \
                patch("sys.stderr", new_callable=io.StringIO) as stderr:
            code = pm.main(args)
        self.assertEqual(code, 1)
        self.assertIn("session identity", stderr.getvalue())
        proof.assert_not_called()
        self.assertEqual(calls, [])

    def test_recovery_lane_can_opt_out_of_session_binding(self):
        existing = lane()
        existing["metadata"]["session_id"] = "other-session"
        fake_bd, calls = recorder([existing])
        args = pm._parser().parse_args([
            "lane", "--repo", "shop", "--lane", "pricing", "--title", "Recovery",
            "--next", "inspect", "--no-session-bind",
        ])
        with patch.object(pm, "bd", fake_bd), \
                patch.object(pm, "worktree_proof", return_value=("/repo", "abc", "feat/recovery")), \
                patch.dict(os.environ, {"POLARIS_SID": "", "CLAUDE_CODE_SESSION_ID": "",
                                        "CODEX_THREAD_ID": ""}, clear=False):
            out, code = pm._lane(args)
        self.assertEqual((out, code), ("lane-1: upserted", 0))
        update = next(c for c in calls if c[:2] == ("update", "lane-1"))
        metadata = json.loads(update[update.index("--metadata") + 1])
        self.assertEqual(metadata["session_id"], "other-session")

    def test_checkpoint_creates_one_lane_with_cockpit_fields(self):
        fake_bd, calls = recorder()
        with patch.object(pm, "bd", fake_bd):
            out = pm.lane_upsert("/vault", "shop", "pricing", "Pricing", "real test", "feat/pricing", ["#12"])
        create = next(c for c in calls if c[0] == "create")
        metadata = json.loads(create[create.index("--metadata") + 1])
        self.assertEqual(out, "lane-new: upserted")
        self.assertEqual(metadata, {"lane": "pricing", "repo": "shop", "branch": "feat/pricing",
                                    "prs": ["#12"], "next": "real test"})
        self.assertEqual(create[create.index("-l") + 1], "kind:lane,repo:shop,lane:pricing")

    def test_checkpoint_updates_the_single_matching_lane_without_duplication(self):
        existing = lane(status="open")
        existing["metadata"].update({"branch": "feat/pricing", "prs": ["#11"]})
        fake_bd, calls = recorder([existing])
        with patch.object(pm, "bd", fake_bd):
            out = pm.lane_upsert("/vault", "shop", "pricing", "Pricing", "ship", "", ["#12"])
        self.assertEqual(out, "lane-1: upserted")
        self.assertFalse(any(c[0] == "create" for c in calls))
        update = next(c for c in calls if c[:2] == ("update", "lane-1"))
        metadata = json.loads(update[update.index("--metadata") + 1])
        self.assertEqual(metadata["branch"], "feat/pricing")
        self.assertEqual(metadata["prs"], ["#11", "#12"])
        self.assertNotIn("--status", update)

    def test_labels_only_vault_lane_is_migrated_instead_of_duplicated(self):
        old = {"id": "pol-jmm", "status": "in_progress",
               "labels": ["kind:lane", "kind:task", "lane:lanes-current"]}
        fake_bd, calls = recorder([old])
        with patch.object(pm, "bd", fake_bd):
            pm.lane_upsert("/vault", "polaris-os", "lanes-current", "Cockpit lanes", "verify")
        self.assertFalse(any(c[0] == "create" for c in calls))
        self.assertTrue(any(c[:2] == ("update", "pol-jmm") for c in calls))

    def test_remote_alias_reuses_the_single_known_lane_canonical_repo(self):
        old = {"id": "lane-1", "status": "open", "labels": ["kind:lane", "repo:widget-app", "lane:backlog"],
               "metadata": {"repo": "widget-app", "lane": "backlog", "prs": ["#1"]}}
        fake_bd, calls = recorder([old])
        with patch.object(pm, "bd", fake_bd), patch.object(pm, "repo_maps_to_worktree", return_value=True):
            pm.lane_upsert("/vault", "widgets", "backlog", "Backlog", "review", prs=["#2"],
                           worktree="/checkout")
        self.assertFalse(any(c[0] == "create" for c in calls))
        update = next(c for c in calls if c[:2] == ("update", "lane-1"))
        metadata = json.loads(update[update.index("--metadata") + 1])
        self.assertEqual(metadata["repo"], "widget-app")
        self.assertEqual(metadata["prs"], ["#1", "#2"])

    def test_same_lane_key_in_unrelated_repos_never_cross_updates(self):
        rows = [
            {"id": "a", "status": "open", "metadata": {"repo": "repo-a", "lane": "backlog"}},
            {"id": "b", "status": "open", "metadata": {"repo": "repo-b", "lane": "backlog"}},
        ]
        fake_bd, calls = recorder(rows)
        with patch.object(pm, "bd", fake_bd), patch.object(pm, "repo_maps_to_worktree", return_value=False):
            pm.lane_upsert("/vault", "repo-c", "backlog", "Backlog", "review", worktree="/repo-c")
        self.assertTrue(any(c[0] == "create" for c in calls))
        self.assertFalse(any(c[0] == "update" for c in calls))

    def test_ambiguous_matching_lanes_refuse_every_write(self):
        fake_bd, calls = recorder([lane("lane-1"), lane("lane-2")])
        with patch.object(pm, "bd", fake_bd), self.assertRaisesRegex(pm.BdError, "2 open lanes"):
            pm.lane_upsert("/vault", "shop", "pricing", "Pricing", "ship", "feat/pricing", ["#12"])
        self.assertEqual([c[0] for c in calls], ["list"])

    def test_close_keeps_lane_open_when_pr_truth_is_mixed_or_unknown(self):
        for states in ({"#12": "MERGED", "#13": "OPEN"}, {"#12": "MERGED", "#13": "UNKNOWN"}):
            with self.subTest(states=states):
                fake_bd, calls = recorder([lane()])
                with patch.object(pm, "bd", fake_bd), patch.object(pm, "live_pr_states", return_value=states):
                    out = pm.lane_upsert("/vault", "shop", "pricing", "Pricing", "none", "feat/pricing",
                                         ["#12", "#13"], close=True)
                self.assertIn("kept open", out)
                self.assertFalse(any(c[0] == "close" for c in calls))

    def test_close_closes_only_when_every_pr_is_live_merged(self):
        fake_bd, calls = recorder([lane()])
        states = {"#12": "MERGED", "#13": "MERGED"}
        with patch.object(pm, "bd", fake_bd), patch.object(pm, "live_pr_states", return_value=states):
            out = pm.lane_upsert("/vault", "shop", "pricing", "Pricing", "none", "feat/pricing",
                                 ["#12", "#13"], close=True)
        self.assertEqual(out, "lane-1: closed (all PRs merged)")
        self.assertTrue(any(c[:2] == ("close", "lane-1") for c in calls))


@unittest.skipUnless(shutil.which("bd"), "bd not installed")
class LaneUpsertRealBd(unittest.TestCase):
    def test_concurrent_lane_commands_create_only_one_lane(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.test"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-qm", "seed", "--allow-empty"], cwd=root, check=True)
        subprocess.run(["bd", "init", "--prefix", "t", "-q", "--skip-agents", "--skip-hooks"],
                       cwd=root, env={**os.environ, "PWD": str(root)}, check=True, timeout=60)
        repo = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-")
        command = [sys.executable, str(MODULE), "lane", "--root", str(root), "--repo", repo,
                   "--lane", "same", "--title", "Same", "--next", "continue"]

        def invoke(index):
            return subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120,
                                  env={**os.environ, "POLARIS_SID": f"session-{index}"})

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(invoke, range(6)))
        self.assertTrue(all(result.returncode == 0 for result in results),
                        [(result.returncode, result.stderr) for result in results])
        rows = json.loads(subprocess.run(
            ["bd", "list", "--label", "lane:same", "--all", "-n", "0", "--json"], cwd=root,
            check=True, capture_output=True, text=True, timeout=60).stdout)
        self.assertEqual(len(rows), 1)

    def test_two_checkpoints_leave_one_lane_with_the_latest_union(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.test"], cwd=root, check=True)
        remote = root / "shop.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], cwd=root, check=True)
        subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
        (root / "seed").write_text("seed\n")
        subprocess.run(["git", "add", "seed"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=root, check=True)
        subprocess.run(["git", "checkout", "-qb", "feat/pricing"], cwd=root, check=True)
        subprocess.run(["bd", "init", "--prefix", "t", "-q", "--skip-agents", "--skip-hooks"],
                       cwd=root, env={**os.environ, "PWD": str(root)}, check=True, timeout=60)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
        base = [sys.executable, str(MODULE), "lane", "--root", str(root), "--repo", "shop",
                "--lane", "pricing", "--title", "Pricing", "--next", "ship"]
        lane_env = {**os.environ, "POLARIS_SID": "test-session"}
        subprocess.run([*base, "--branch", "feat/pricing", "--prs", "#11"], cwd=root, check=True,
                       capture_output=True, text=True, timeout=60, env=lane_env)
        subprocess.run([*base, "--prs", "#12"], cwd=root, check=True, capture_output=True,
                       text=True, timeout=60, env=lane_env)
        rows = json.loads(subprocess.run(["bd", "list", "--label", "lane:pricing", "--json"], cwd=root,
                                         check=True, capture_output=True, text=True, timeout=60).stdout)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["metadata"]["branch"], "feat/pricing")
        self.assertEqual(rows[0]["metadata"]["prs"], ["#11", "#12"])
        self.assertEqual(rows[0]["metadata"]["worktree"], str(root.resolve()))
        self.assertEqual(rows[0]["metadata"]["head"], head)
        self.assertEqual(rows[0]["metadata"]["session_id"], "test-session")

        mismatch = subprocess.run([*base[:base.index("shop")], "wrong", *base[base.index("shop") + 1:]],
                                  cwd=root, capture_output=True, text=True, timeout=60, env=lane_env)
        self.assertEqual(mismatch.returncode, 1)
        self.assertIn("does not match worktree repo shop", mismatch.stderr)

    def test_linked_worktree_uses_the_primary_checkout_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "vault"
            checkout = Path(tmp) / "project"
            linked = Path(tmp) / "linked"
            (vault / "scripts").mkdir(parents=True)
            (vault / "scripts/pm_view_sources.py").write_text(
                f"from pathlib import Path\ndef repo_path(repo): return Path({str(checkout)!r})\n")
            subprocess.run(["git", "init", "-q", str(checkout)], check=True)
            subprocess.run(["git", "-C", str(checkout), "-c", "user.name=T", "-c", "user.email=t@example.test",
                            "commit", "-qm", "seed", "--allow-empty"], check=True)
            subprocess.run(["git", "-C", str(checkout), "worktree", "add", "-qb", "feat/change", str(linked)],
                           check=True)
            self.assertTrue(pm.repo_maps_to_worktree(str(vault), "project", str(linked)))

    def test_local_repo_without_remote_uses_directory_identity_and_git_branch(self):
        root = Path(tempfile.mkdtemp(prefix="voice-agents-"))
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.test"], cwd=root, check=True)
        (root / "seed").write_text("seed\n")
        subprocess.run(["git", "add", "seed"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=root, check=True)
        slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-")
        top, _head, branch = pm.worktree_proof(str(root), str(root), slug)
        self.assertEqual(top, str(root.resolve()))
        self.assertTrue(branch)


if __name__ == "__main__":
    unittest.main()
