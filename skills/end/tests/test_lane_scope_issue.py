"""A repo whose _polaris/config.yml says `lanes: scope-issue` keeps its lane on the scope issue and main.

The 2026-12-20 failure: a reopened product panel ran plain `bd` in its worktree, opened the repo db
and could not find its lane, which /end had written as a kind:lane bead in the vault db; the data the
lane needed lived only in a transcript, and Markdown session logs sat on lane branches that never
merged. pm-pannelli 2.0.0 (#3594) already said the scope issue is the record, never a bead.

Here /end writes no bead anywhere: the session log stays Markdown in the repo, the lane's row is one
file `_polaris/lanes/<lane>.md`, both reach main through the session rake whether or not the lane
merges, and the close posts the handoff on the scope issue and removes the row.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SESSION, RAKE = SCRIPTS / "pm_session.py", SCRIPTS / "session_rake.py"
PM = Path(__file__).resolve().parents[3] / "scripts" / "pm.py"
OPT_IN = ("tracker:\n  github_repo: acme/shop\nsession:\n  rake_merge: false\n"
          "lanes: scope-issue  # the lane record is the scope issue\n")
FAKE = """#!/bin/sh
{ printf '%s' "$(basename "$0")"; for a in "$@"; do printf ' %s' "$a"; done; echo; } >> "$CALLS"
if [ "$(basename "$0")" = gh ] && [ "$1 $2" = "issue comment" ]; then cat >> "$BODIES"; fi
if [ "$(basename "$0")" = gh ] && [ "$1 $2" = "pr list" ] && [ -n "$MERGED_HEAD" ]; then echo "$MERGED_HEAD"; fi
exit 0
"""
HANDOFF = ["--issue", "42", "--login", "ana", "--done", "#12 merged at abc1234",
           "--data", "_polaris/lanes/voci/voci.md", "--left", "the voce b"]


def _run(args, cwd, **kw):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120, **kw)


def _git(repo, *args):
    r = _run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], repo)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class ScopeIssueLane(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()  # git answers /private/var on macOS
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vault, self.main, self.bin = self.tmp / "vault", self.tmp / "shop", self.tmp / "bin"
        for path in (self.vault, self.main, self.bin):
            path.mkdir()
        (self.vault / "config.yml").write_text("pm: beads\n")  # a beads vault beside the repo
        for tool in ("bd", "gh"):
            (self.bin / tool).write_text(FAKE)
            (self.bin / tool).chmod(0o755)
        self.origin = self.tmp / "shop.git"
        _run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], self.tmp)
        _git(self.main, "init", "-q", "-b", "main")
        _git(self.main, "remote", "add", "origin", str(self.origin))
        _git(self.main, "config", "polaris.login", "ana")
        _git(self.main, "config", "user.name", "t")
        _git(self.main, "config", "user.email", "t@example.invalid")
        (self.main / "_polaris").mkdir()
        (self.main / "_polaris" / "config.yml").write_text(OPT_IN)
        _git(self.main, "add", "_polaris/config.yml")
        _git(self.main, "commit", "-q", "--no-verify", "-m", "seed")
        _git(self.main, "push", "-q", "origin", "main")
        _git(self.main, "remote", "set-head", "origin", "main")
        self.wt = self.tmp / "wt"
        _git(self.main, "worktree", "add", "-q", "-b", "feat/voci", str(self.wt))
        (self.wt / "code.py").write_text("x = 1\n")
        data = self.wt / "_polaris" / "lanes" / "voci" / "voci.md"
        data.parent.mkdir(parents=True)
        data.write_text("| voce | trace |\n| a | t-1 |\n")
        _git(self.wt, "add", "code.py", "_polaris/lanes/voci/voci.md")
        _git(self.wt, "commit", "-q", "--no-verify", "-m", "work")
        _git(self.wt, "push", "-q", "-u", "origin", "feat/voci")
        self.head = _git(self.wt, "rev-parse", "HEAD")
        self.log = self.wt / "_polaris" / "team" / "ana" / "sessions" / f"{date.today()}-@ana.md"
        self.row = self.wt / "_polaris" / "lanes" / "voci.md"
        self.calls, self.bodies = self.tmp / "calls.log", self.tmp / "bodies.log"
        self.env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "CALLS": str(self.calls),
                    "BODIES": str(self.bodies), "POLARIS_SID": "sid-1", "POLARIS_VAULT": str(self.vault)}

    def _write_log(self):
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.log.write_text("## 10:00 — Voci · wt: wt · branch: feat/voci\n- Done: x\n")

    def _lane(self, *extra, **env):
        return _run([sys.executable, str(SESSION), "lane", "--root", str(self.vault),
                     "--worktree", str(self.wt), "--repo", "shop", "--lane", "voci",
                     "--title", "Voci", "--next", "compare the voci", *extra], self.tmp,
                    env={**self.env, **env})

    def _called(self, tool=""):
        lines = self.calls.read_text().splitlines() if self.calls.exists() else []
        return [c for c in lines if c.startswith(tool)]

    def _rake(self, command="apply", cwd=None, land=True):
        r = _run([sys.executable, str(RAKE), command, "--merge"], cwd or self.wt, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        branch = f"chore/sessions-ana-{date.today()}"
        files = _git(self.main, "ls-tree", "-r", "--name-only", f"origin/{branch}") if \
            _git(self.main, "fetch", "-q", "origin") == "" else ""
        if land:
            _git(self.main, "push", "-q", "origin", f"origin/{branch}:refs/heads/main")  # CI auto-lands it
        return set(files.splitlines())

    def _checkpoint(self):
        _git(self.wt, "add", "-A", "_polaris")
        _git(self.wt, "commit", "-q", "--no-verify", "-m", "docs(sessions): checkpoint", "--", "_polaris")

    def test_the_session_s_own_diary_file_is_the_lane_log(self):
        """One diary file per session (2026-12-21): the lane names THIS session's file, not the daily one."""
        mine = self.log.parent / f"{date.today()}-0930-sid1.md"
        mine.parent.mkdir(parents=True, exist_ok=True)
        mine.write_text("## 09:30 — Voci · wt: wt · branch: feat/voci\n- Done: x\n")
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"log: _polaris/team/ana/sessions/{mine.name}", self.row.read_text())

    def test_a_lane_that_never_merges_has_its_log_and_row_on_main_and_no_bead(self):
        self._write_log()
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        row = self.row.read_text()
        for line in ("scope: acme/shop#42", "branch: feat/voci", f"head: {self.head[:12]}",
                     "why: Voci", "done: #12 merged at abc1234", "stopped: the voce b",
                     "next: compare the voci", "data: _polaris/lanes/voci/voci.md",
                     f"log: _polaris/team/ana/sessions/{date.today()}-@ana.md"):
            self.assertIn(line, row)
        self.assertEqual(self._called("bd"), [])
        self.assertEqual(self._called("gh"), [])  # a checkpoint posts nothing: no noise on the issue
        _git(self.wt, "add", "_polaris/lanes/voci.md", str(self.log))
        _git(self.wt, "commit", "-q", "--no-verify", "-m", "docs(sessions): checkpoint", "--",
             "_polaris/lanes/voci.md", str(self.log))
        on_main = self._rake()
        self.assertTrue({"_polaris/lanes/voci.md", f"_polaris/team/ana/sessions/{date.today()}-@ana.md",
                         "_polaris/lanes/voci/voci.md"} <= on_main, on_main)
        self.assertNotIn("code.py", on_main)  # the lane itself never merged

        time.sleep(1.1)  # the close commit is newer than main's copy of the row
        r = self._lane(*HANDOFF, "--close")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.row.exists())
        self.assertEqual([c.split(" --body")[0] for c in self._called("gh issue")],
                         ["gh issue comment 42 --repo acme/shop"])
        body = self.bodies.read_text()
        head = _git(self.wt, "rev-parse", "HEAD")  # the docs commit: unpushed, and allowed to be
        for line in (f"feat/voci @ `{head[:12]}`", "done: #12 merged at abc1234",
                     "data: _polaris/lanes/voci/voci.md", "left: the voce b", "next: compare the voci"):
            self.assertIn(line, body)
        commit = _run(["bash", str(SCRIPTS / "session_commit.sh"), "--end", str(self.row)], self.wt,
                      env=self.env)  # end step 10 lands the row's deletion
        self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)
        self.assertNotIn("_polaris/lanes/voci.md", _git(self.wt, "ls-files", "_polaris/lanes"))
        self.assertNotIn("_polaris/lanes/voci.md", self._rake())
        self.assertEqual(self._called("bd"), [])

    def test_a_panel_stopped_before_end_is_swept_to_main_from_its_worktree(self):
        self._write_log()
        self.assertEqual(self._lane(*HANDOFF).returncode, 0)  # row and log written, never committed
        on_main = self._rake("sweep", cwd=self.main)  # the PM's close, from the main checkout
        self.assertTrue({"_polaris/lanes/voci.md", f"_polaris/team/ana/sessions/{date.today()}-@ana.md"}
                        <= on_main, on_main)
        self.assertNotIn("code.py", on_main)
        self.assertEqual(_git(self.wt, "status", "--porcelain", "--", "_polaris"),
                         "?? _polaris/lanes/voci.md\n?? _polaris/team/")  # the panel's tree is untouched
        self.assertEqual(_git(self.main, "branch", "--list", "polaris-sweep/*"), "")

    def test_end_refuses_a_lane_it_cannot_hand_off(self):
        self._write_log()
        cases = [([], "--issue"),
                 (HANDOFF[:4], "--done"),
                 (HANDOFF[:-3] + ["_polaris/lanes/voci/nope.md", "--left", "none"], "nope.md")]
        for extra, why in cases:
            with self.subTest(why=why):
                r = self._lane(*extra)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn(why, r.stderr)
        self.log.unlink()
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("session log", r.stderr)
        self._write_log()
        (self.wt / "code.py").write_text("x = 2\n")
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("code.py", r.stderr)
        _git(self.wt, "commit", "-q", "--no-verify", "-am", "more")
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("not pushed", r.stderr)
        self.assertFalse(self.row.exists())
        self.assertEqual(self._called("bd") + self._called("gh issue"), [])

    def test_the_session_diary_stays_markdown_in_the_repo(self):
        r = _run([sys.executable, str(SESSION), "home", "--repo-root", str(self.wt)], self.tmp, env=self.env)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "SESSION_HOME=file"), r.stderr)

    def test_precompact_refreshes_the_row_in_the_worktree_and_writes_no_bead(self):
        self._write_log()
        self.assertEqual(self._lane(*HANDOFF).returncode, 0)
        _git(self.wt, "commit", "-q", "--no-verify", "--allow-empty", "-m", "later")
        payload = '{"hook_event_name": "PreCompact", "cwd": "%s", "session_id": "sid-2"}' % self.wt
        r = _run([sys.executable, str(PM), "precompact", "--repo", str(self.vault)], self.tmp,
                 env=self.env, input=payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"head: {_git(self.wt, 'rev-parse', 'HEAD')[:12]}", self.row.read_text())
        self.assertIn("checkpoint: precompact", self.row.read_text())
        self.assertEqual(self._called("bd"), [])

    def test_a_second_rake_the_same_day_carries_a_closed_row_and_new_entries(self):
        # review 2026-12-20: the day's rake branch already deleted the row, so `git add <row>` died
        # and no log landed until that PR merged; and main changing the row crashed the catch-up
        self._write_log()
        self.assertEqual(self._lane(*HANDOFF).returncode, 0)
        self._checkpoint()
        self._rake()
        time.sleep(1.1)
        self.assertEqual(self._lane(*HANDOFF, "--close").returncode, 0)
        self._checkpoint()
        self._rake(land=False)  # the PR stays open: rake_merge is false
        _git(self.main, "pull", "-q", "--ff-only", "origin", "main")
        (self.main / "_polaris" / "lanes" / "voci.md").write_text("edited on main\n")
        closed = int(_git(self.wt, "log", "-1", "--format=%ct", "--", "_polaris/lanes/voci.md"))
        r = _run(["git", "commit", "-q", "--no-verify", "-am", "row edited on main, before the close"],
                 self.main, env={**os.environ, "GIT_COMMITTER_DATE": f"@{closed - 5} +0000"})
        self.assertEqual(r.returncode, 0, r.stderr)
        _git(self.main, "push", "-q", "origin", "main")
        time.sleep(1.1)
        with self.log.open("a") as f:
            f.write("\n## 18:00 — Voci again · wt: wt · branch: feat/voci\n- Done: y\n")
        self._checkpoint()
        on_branch = self._rake(land=False)
        self.assertNotIn("_polaris/lanes/voci.md", on_branch)
        log = _git(self.main, "show", f"origin/chore/sessions-ana-{date.today()}:"
                                      f"_polaris/team/ana/sessions/{date.today()}-@ana.md")
        self.assertIn("Voci again", log)

    def test_a_pushed_lane_closes_whatever_its_upstream_says(self):
        self._write_log()
        _git(self.wt, "branch", "--set-upstream-to", "origin/main")  # checkout -b x origin/main
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        _git(self.wt, "push", "-q", "origin", "--delete", "feat/voci")  # squash-merged, branch deleted
        _git(self.wt, "fetch", "-q", "--prune", "origin")
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)  # gh knows no merged PR: not pushed
        self.assertIn("not pushed", r.stderr)
        r = self._lane(*HANDOFF, "--close", MERGED_HEAD=self.head)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_checkpoint_never_deletes_a_missing_path_outside_lanes(self):
        plan = self.wt / "_polaris" / "plans" / "open" / "x.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("plan\n")
        _git(self.wt, "add", str(plan))
        _git(self.wt, "commit", "-q", "--no-verify", "-m", "plan")
        plan.unlink()  # moved to done/ by hand, still named by a stale checkpoint list
        self._write_log()
        r = _run(["bash", str(SCRIPTS / "session_commit.sh"), str(self.log), str(plan)], self.wt,
                 env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("_polaris/plans/open/x.md", _git(self.wt, "ls-tree", "-r", "--name-only", "HEAD"))

    def test_a_dirty_session_file_with_a_space_is_not_code(self):
        self._write_log()
        (self.log.parent / "nota è.md").write_text("x\n")  # git quotes this path without -z
        r = self._lane(*HANDOFF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_sweep_never_brings_back_a_row_closed_elsewhere(self):
        self._write_log()
        self.assertEqual(self._lane(*HANDOFF).returncode, 0)
        self._checkpoint()
        self._rake()
        self.row.write_text(self.row.read_text() + "touched\n")  # precompact, never committed
        time.sleep(1.1)
        _git(self.main, "pull", "-q", "--ff-only", "origin", "main")
        _git(self.main, "rm", "-q", "_polaris/lanes/voci.md")  # closed from another panel
        _git(self.main, "commit", "-q", "--no-verify", "-m", "lane closed")
        _git(self.main, "push", "-q", "origin", "main")
        time.sleep(1.1)
        r = _run([sys.executable, str(RAKE), "sweep"], self.main, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("rake: _polaris/lanes/voci.md", r.stdout)
        self.assertIn("older than origin/main — not raked: _polaris/lanes/voci.md", r.stdout)


if __name__ == "__main__":
    unittest.main()
