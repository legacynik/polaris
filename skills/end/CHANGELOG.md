# Changelog — end

## 1.47.2 — 2026-12-21

- `prune_threads.py --selfcheck` builds its fixture before it empties PATH: the fixture writer runs git, so the selfcheck failed on any machine without a pre-existing fixture.

## 1.47.1 — 2026-12-21

- Public-package hygiene, no behaviour change: product and customer names replaced by generic words in references, tests and history; the Step 6 heading is English; the description names `bd` (Beads) as a hard dependency; the resolver rule is owned by `start`, `close.md` points to it.

## 1.47.0 — 2026-12-21

- The diary writes itself (benchmark winner, plan harness-memory-gbrain §9): `hooks/session_diary_hook.py`
  on SessionEnd and PreCompact, detached, one Haiku call, appends an «auto» entry to this session's file
  (`session_log.py`; only what is new, never a second file); rule candidates go to gbrain `correct` as
  drafts. `/end` stays optional and its entries are what the auto entry does not repeat.

## 1.46.0 — 2026-12-21

- One diary file per session (owner 2026-12-21): `team/<login>/sessions/<date>-<HHMM>-<sid8>.md`, named at
  the first write and kept for the whole session, so parallel panels of one login never share a file.
  No session id → the old daily `<date>-@<login>.md`. New `scripts/session_log.py` (path, list, newest:
  both shapes, newest first); `checkpoint.sh`, `pm_session.py lane` and `references/close.md` use it.
- The lessons step runs on every call, checkpoint included: `- Lesson: none` is a valid answer, and
  `verify` warns (never fails) on an entry with no `- Lesson:` line.
- The diary is also written when a PR opens, from its body, with `Lezione:` lines recorded
  (`hooks/pr_diary_hook.py`, PostToolUse on Bash).

## 1.45.0 — 2026-12-21

- Diary file restored at owner's request (2026-12-21): planning sessions without a PR need it; the PR body stays the diary for code work.
- Reverts c76c5329: `/end` writes `team/<login>/sessions/` again.

## 1.43.0 — 2026-12-20

- Decisions reach the lane without `/end`: the Stop hook writes `metadata.last_decision` on the lane
  `pm_session.bound_lane` returns (the rule PreCompact now shares); PreCompact's checkpoint is one JSON
  line (event, branch, doing, next, decision, blocker, links) written only when `next` or the decision
  changed. The hook scratch keeps only corrections and decisions.

## 1.42.0 — 2026-12-20

- `/end` is optional (decision 2026-12-20): resume comes from the lane bead at SessionStart, lessons
  publish themselves, scratch older than 7 days is pruned once a day (`hooks/session_maintenance.py`).
- One vault resolver, `pm_session.vault_root` behind `home`: `$POLARIS_VAULT`, the main checkout when
  it holds a Beads database, the one-line `~/.polaris/vault`, else exit 2. A clone of the vault without
  a database (the old `~/.polaris-skills`) never takes a write; the lane lock lives in the vault's `.beads`.
  New `pm_session.py main --repo-root`.
- `checkpoint.sh` takes the main checkout and the vault from `pm_session.py` (no own `git worktree
  list`), reads the one scratch dir the stop hook writes instead of globbing three, retires the
  cockpit of the resolved vault.

## 1.41.0 — 2026-12-19

- One record per lane for a repo whose `_polaris/config.yml` says `lanes: scope-issue` (owner 2026-12-20,
  pm-pannelli 2.0.0): a reopened product-repo panel could not find its `kind:lane` bead, which lived in the
  vault db while plain `bd` opened the repo db, and the lane's data lived only in a transcript. There
  `pm_session.py lane` writes no bead: the row `_polaris/lanes/<lane>.md` (scope, branch, PR, head, why,
  done, stopped, next, data, log), refused without today's session log, with uncommitted or unpushed
  code, or with `--data` not committed; `--close` posts the handoff on the scope issue and deletes the
  row. `home` answers `SESSION_HOME=file`: the session log is Markdown in the repo again.
- `session_rake.py` rakes `<root>/lanes/` with the session logs (a deleted row is deleted upstream, lane
  data committed with code still rakes) and gains `sweep`: the session logs and rows left uncommitted in
  every worktree, snapshotted into throwaway refs, so a panel stopped before `end` still reaches main.
  The PreCompact hook refreshes the row's head in the worktree, no bead. Tests:
  `test_lane_scope_issue.py`, RED first, break and end suite green.
- Fresh review before publishing: a second rake the same day no longer dies on a row its branch already
  deleted, nor on main changing that row; "pushed" means held by a remote branch or by the merged PR's
  head (an upstream on main or deleted after a squash merge no longer refuses); quoted porcelain paths
  are read with `-z`; `session_commit.sh` stages a missing tracked path only for a lane row; a sweep is
  dated by the files, so a row closed elsewhere does not come back; `--login` is a slug. Five more tests.

## 1.40.1 — 2026-12-18

- `week` is retired: the Not-for list and the weekly-todo step no longer name it.

## 1.40.0 — 2026-12-18

- Follow-ups go through `issue-contract` `route.py`, never `bd create`; a product or business question for a person is one line of the close summary, never a bead.

## 1.39.0 — 2026-12-15

- Close gate `checkpoint.sh close-gate` (owner 2026-12-15): a harvest still owed refuses the close
  (exit 1); today's diary, or yesterday's for a session that crossed midnight, closes naming it; a
  diary path that is not a readable file (unreadable, a directory, a broken link) refuses; no diary and no harvest owed closes with «nothing to
  record», which goes in the end record. Before, step 7's `test -r <diary>` blocked a session that kept
  its result in its bead (b3020d44, 15/12). Tests: `test_close_gate_nothing_to_record.py`, RED first,
  break and end suite green.

## 1.38.1 — 2026-12-15

- The harvest of a product repo beside a beads vault also reads `<vault>/sessions/scratch/<login>/`,
  where the Stop hook now writes (it no longer writes into the product).

## 1.38.0 — 2026-12-13

- Bind the active session to its verified lane for PreCompact. A session checkpoint without a
  harness ID is refused; recovery tooling opts out explicitly and preserves any existing binding.
  Save at meaningful boundaries. A local Beads lock serializes lane list/create/update so concurrent
  sessions cannot create duplicate lane keys.
- Beads checkpoints and closes upsert one `kind:lane` record keyed by repo and lane. Repeated
  checkpoints preserve the branch and union PRs; duplicate open keys refuse. A close queries live
  PR state through the cockpit source and closes only when every referenced PR is `MERGED`; open,
  closed-unmerged or unknown truth leaves the lane open. Each update records the verified caller
  worktree, Git branch and HEAD for `bd history <id>` retrospective audit. Checkout/remote aliases
  reuse the unique existing lane slug. The generated JSON and page refresh next.

## 1.37.0 — 2026-12-13

- The close clears the desk unasked (step 11, founder 2026-12-13: «end vuol dire gestisci tutto»):
  merged worktrees and branches closed, this session's open PRs driven to merge or named with the
  owner's decision, stray vault records committed, background tasks stopped, every follow-up a bead
  with a due date. Open items in the summary carry their bead id.
- `lane_phase.sh`: on the default branch, clean and level with its remote, it prints `MAIN_LANDED`
  instead of asking git-power for a PR that a direct-to-main repo (the vault) never opens.

## 1.36.0 — 2026-12-10

- The ContextPack's session engine is retired (ADR 0003): the checkpoint no longer calls
  `session_gate.py note`, and the close gate is `harvest-pending` plus a readable session log
  (`test -r`), not `session_gate.py close`. The brief selfcheck now proves no `PACK`/`AREA:` line.

## 1.35.0 — 2026-12-09

- `checkpoint.sh` stops (exit 2) on `PM_MODE=error`, a `pm_mode.py` crash or any non-zero exit, instead of
  running the Markdown flow, which wrote the retired session files and cockpit; it reads stdout only.
- `state_upsert.py thread` refuses (exit 2) a cockpit lane line in beads, product-beads or error mode,
  naming `pm_session.py note`: an old-context product-repo panel rewrote the retired cockpit on 2026-12-09.

## 1.34.0 — 2026-12-09

- Beads mode, vault and product repos: `checkpoint.sh prepare` names no session log and no cockpit, and
  `verify "<title>"` passes on today's bead note with that title instead of failing «no session log»
  (which pushed panels to write the file anyway). `pm_session.py noted` does the read; `retire-cockpit`
  deletes the vault's stale `state/current.md`, run by `prepare` in the vault (lane-pm plan 5B.live).
- `pm_mode.py` says `PM_MODE=product-beads vault=<V> repo=<R>` in a product repo beside a beads vault, so
  step 1 takes the Beads path there too (the product-repo panels read `markdown` and ran the file close).

## 1.33.0 — 2026-12-06

- Product repos: the session diary goes to the company Beads (`pm_session.py home|note --repo|last`), never
  the repo — committed on local main it never reached GitHub and main diverged (founder 2026-12-06).
  Rule in `start/references/beads-mode.md`.

## 1.32.2 — 2026-12-03

- The day's rake branch, when it already exists, first merges origin in (session paths take the
  content just computed, others origin's): after its earlier PR squash-merged and origin moved,
  the grown branch conflicted (product-app#3126). Nothing is force-pushed.
- Two sessions of the day writing the same `handoff/<date>.md` (a Claude and a Codex lane) both
  land, one after the other; before, the rake kept only the newer and dropped the other.

## 1.32.1 — 2026-12-03

- The week plan's three-way base is the newest local version origin already holds by content, not by
  blob: a rake that merged a concurrent upstream edit leaves origin with a text no local version
  equals, and the next tick conflicted (a product repo, 2026-12-03). `git merge-file` still
  conflicts on two edits in adjacent rows; that one is named, never forced.
- A close in Codex (or any harness without Claude Code's scratch stop hook) owes no harvest: it
  stopped on `HARVEST_PENDING=unknown` whenever Claude sessions had written scratch that day. In
  Claude Code the session id now defaults from `CLAUDE_CODE_SESSION_ID`, so `POLARIS_SID` is optional.

## 1.32.0 — 2026-12-02

- `session_rake.py` also rakes the week plan from the local default branch, merged three-way with
  origin's; a conflict is named, never forced. `sync` exits 0 with a reminder when everything that
  differs waits in the login's open rake PR. Every product-repo `/end` printed «NOT closed» for these
  two reasons, though nothing was wrong.
  The merge base is the newest local version origin already holds, so a week ticked again after a
  squash-merged rake PR merges clean instead of conflicting.

## 1.31.0 — 2026-12-01

- `end` no longer opens a bead for a check when a lesson recurs or cost an incident. It proposes a
  check only for a real failure or a data, secret or production risk; the founder decides. Not based
  on the retro comparison, which did not measure real `end` use.

## 1.30.0 — 2026-12-01

- `session_rake.py` also rakes the lessons and the occurrence ledger from the local default branch, and
  `apply` and `sync` also run in the declared vault. The ledger is joined line by line, never overwritten.
  Five lessons had stayed on the vault's local main, which could no longer fast-forward.

## 1.29.0 — 2026-12-01

- Beads mode (vault): the session log is a note through `scripts/pm_session.py` on the claimed bead or
  the day's `session @<login> <date>` bead; lane line, prune, handoff file and session gate are skipped.
  Markdown mode unchanged. Steps in `start/references/beads-mode.md`.

## 1.28.1 — 2026-11-25

- `session_rake.py apply` skips a session path that the base's `.gitignore` excludes and names it
  ("ignored by <base> — not raked: <path>") instead of letting `git add` refuse the whole rake;
  with nothing left it pushes nothing and opens no PR.

## 1.28.0 — 2026-11-25

- `session_commit.sh`: a forbidden path in the set (`state/current.md`, `.env*`) is dropped and named, exit 2,
  and the other paths still land. Before, one forbidden path refused the whole set: on 2026-11-23 a close
  passed `_polaris/state/current.md` with its log and the session log never landed (13 sessions since
  2026-10-20 hit the same refusal). Test: `tests/test_session_commit_forbidden.py` (RED recorded,
  `state/tdd/end-forbidden-path.jsonl`).
- Close ends with `checkpoint.sh verify`, and a non-zero step makes the first output line `NOT closed —
  <step>: <refusal>`. Three 2026-11-23 closes reported «Sessione chiusa» after a refused commit or rake.

## 1.27.1 — 2026-11-25

- Points at `shipol` (was `ship`): the Polaris door was renamed to stop colliding with the host's /ship. Behaviour unchanged.

## 1.27.2 — 2026-11-18 — the checkpoint checks the diary too

- `checkpoint.sh verify` fails while this session's diary has lines not yet harvested into the daily log, the
  same check the close runs: a checkpoint and a close both leave the diary in the daily.

## 1.27.1 — 2026-11-18 — end does only its three jobs

- `experiment-line` removed: end moves the scratch into the daily session log, writes the lessons, and leaves a
  handoff when work is open. Whether an experiment has its record is the repository's check (CI, its eval rules),
  not a guess read from the scratch.

## 1.27.0 — 2026-11-18 — the close gates

- `checkpoint.sh harvest-pending`: non-zero while this session's scratch has lines after its last
  watermark, naming the file and saying to run `harvest-slice`, distill the corrections into lessons
  with `lesson_record.py`, then `harvest-done`. Several sessions today and no `POLARIS_SID` refuses too.
- `checkpoint.sh experiment-line`: when this session's scratch (since its last watermark of an earlier
  day) shows an experiment — a model spend (a number next to `$` or USD), or a verdict written as one
  (`Verdetto:`/`Verdict:` + KEEP|REVERT|PASS|BELOW_BAR|REGRESSED|NOT_RUN, or BELOW_BAR|REGRESSED|NOT_RUN
  anywhere); words like eval, giro or a bare PASS do not count — refuses unless the index declared as `outputs.experiment_index` in the
  contract has more lines than at midnight. No key → one `EXPERIMENT_INDEX=undeclared` line, no check.
- `session_commit.sh`: a path inside the declared vault (`session_gate.py vault`) is committed there by
  pathspec, same message and login, only when the vault is on its default branch; a path outside both
  repositories, or a vault on another branch, is refused with exit 2 and the other paths still land.
- SKILL.md step 7 runs both gates before `session_gate.py close`; step 10 names the vault commit.
- Tests: `tests/test_close_gates.py`, `tests/test_session_commit_vault.py`.

## 1.26.0 — 2026-10-26 — the session rake

- New `scripts/session_rake.py` (founder, 2026-10-26: every day's session log reaches the default
  branch the same day). `plan` lists, read-only, the session-only commits on any local branch that
  origin/<default> lacks, the newest version of each path and the commits that are `mixed — not
  raked`, and never a version older than origin's last change to that path; `apply` writes those versions in a throwaway worktree on origin/<default>, pushes
  `chore/sessions-<login>-<date>` and opens or updates one docs PR, merged only with `--merge`
  and `session.rake_merge: true` in config.yml (default false); `sync` puts the local default
  branch back on origin/<default> with `reset --keep` (or `branch -f`) only when its extra commits
  are session-only and identical upstream, and changes nothing otherwise.
- A session log is combined by entry, never chosen: the raked file is the union of origin's and
  every branch's `## HH:MM — ` entries, each once, in time order, so two branches appending to one
  day's log both survive; `sync` counts a log whose entries are all upstream as upstream. Files
  without entries (handoffs) keep newest-wins. The rake PR adds `merge=union` for
  `team/*/sessions/*.md` and `team/*/handoff/*.md` to the contract root's `.gitattributes`, so the
  feature branch that merges after its log was raked does not conflict.
- The close runs `apply --merge` then `sync` after landing the handoff (`references/close.md`,
  Step 5b). Checkpoints still commit where you are: `session_commit.sh` carries the dated
  amendment under the 2026-09-04 note.

## 1.25.2 — 2026-10-26

- `references/bypass-test.md` runs `session_gate.py` from the installed skill, not from the lab path `skills-suite/`, which an installed package does not have.

## 1.25.1 — 2026-10-26

- A `- Decision:` pointer may name a DEC record (`decisions/<DEC-id>.md`) that `/architecture decide`
  wrote: verify passes when that file is committed and clean, before it only looked for a heading
  of `decisions.md`.
- `prepare` refusing a dirty ledger now says what to do: commit what `/architecture decide` or
  `lesson_record.py` just wrote, pathspec-only, then run again.
- The `NO_SUCH_ROW` message names `/end checkpoint`, no longer `/update`.

## 1.25.0 — 2026-10-25 — absorbed `update`

- One skill saves the session (founder, 2026-10-25: «if the lane is closed, end leaves no handoff;
  if there is still work, it also leaves the handoff»). Default `/end` closes; "checkpoint / save
  progress / salva" or `/end checkpoint` is a mid-session checkpoint that keeps the session open.
- Every call: one session-log entry, your one lane line rewritten in the cockpit
  (`state_upsert.py thread`), lessons only through `lesson_record.py`, the session's decisions
  listed with their homes, a pathspec-only commit. The close adds the gate, the prune against git
  and the tracker, and finalize on `READY_FINALIZE`.
- Handoff file only while the lane has open work: closed = `lane_phase.sh` printed `READY_FINALIZE`
  and In progress, Next session and Blocker are `none`; every other answer writes it.
- Decisions are never written by `end`: each goes through `/architecture decide` (a hook refuses a
  hand-written ADR, DEC, `decisions.md` or `ARCHITECTURE.md`). `## Where this goes` is now `none`.
- Moved from `update` unchanged in behaviour: `scripts/` (`checkpoint.sh`, `session_commit.sh`,
  `state_upsert.py`, `state_close.py`, `state_priorities.py`, `recent_context.py`, `todos_roll.py`,
  `state_lines.py`, `state_lock.py`, `state_sections.py` and the selfchecks), `tests/`, the full
  procedure as `references/checkpoint.md`, its bypass cases as B7–B11. `prune_threads.py` imports
  its siblings from its own directory. Eval: update's checkpoint triggers are positives here, its
  read-intent and meta negatives come with them (22 cases, 12 checks). Output ends with `**Next:**`.

## 1.24.1 — 2026-10-25

- Public-package clean (C5): CHANGELOG provenance names the public package repo, not its owner login.

## 1.24.0 — 2026-10-24

- Rewritten to the 60-line form with `lifecycle`, `io`, `status: active`, the ◇ description; the
  full procedure lives in `references/close.md`.
- Lessons are written only through `scripts/lesson_record.py` into `records/` (never
  `lessons.md`); a recurrence (`OCCURRENCE`, or a family that already holds another lesson) or an
  incident opens one bead
  `kind:followup src:lesson` naming the check to build (operating model §7). Decisions follow §6:
  ledger entry, or a DEC file with a probe when it must be enacted. `end` does not close plans:
  `plan close` runs from `ship`.
- Scripts: real `--selfcheck` on `merge_truth.py`; `lane_phase.sh` messages in English; `wt_sweep.sh` selfcheck assertion can now fail
  and a branch `git branch -d` refuses is named (RED `.rosso/b6a-wt-sweep.jsonl`).
- New: `references/bypass-test.md`, `eval/` (11 trigger cases, 5 checks, split), `tests/`. Plan unit B6a.

## 1.23.5 — 2026-10-24

- Imported into polaris-os `skills-suite/` from the public package repo at 8fdfee9 (`polaris/skills/end`).
- Version bump: patch (import), from 1.23.4. Plan: `docs/modules/polaris-harness/plans/open/2026-10-24-skills-lab-and-public-repo.md`.

## Absorbed history — update

### 3.4.1 — 2026-10-25

- Public-package clean (C5): CHANGELOG provenance names the public package repo, not its owner login.

### 3.4.0 — 2026-10-24

- Rewritten to the 60-line form with `lifecycle`, `io`, `status: active`, the ◇ description;
  `model:` removed (a skill names no model). Details in `references/procedure.md`.
- Lessons: recorded through `scripts/lesson_record.py`, and `- Lesson:` names the record id it
  printed; `checkpoint.sh verify` checks that id in `records/` (lessons.md is a retired pointer the
  vault gate refuses). Decision pointers unchanged.
- Scripts: real `--selfcheck` everywhere; `session_commit.sh` names paths it could not unstage
  (`STILL STAGED`) instead of claiming the index was restored, and never claims it when the
  index cannot be read, and the forbidden-file abort
  unstages every session path (RED `.rosso/b6a-session-commit.jsonl`); `checkpoint.sh verify`
  names an unreadable cockpit (RED `.rosso/b6a-checkpoint-verify.jsonl`); `--end` refuses a
  pre-staged `occurrences.jsonl`; `plan-week` → `week` in the state writers.
- New: `references/bypass-test.md`, `tests/`; `eval/` kept. Plan unit B6a.

### 3.3.4 — 2026-10-24

- Imported into polaris-os `skills-suite/` from the public package repo at 8fdfee9 (`polaris/skills/update`).
- Version bump: patch (import), from 3.3.3. Plan: `docs/modules/polaris-harness/plans/open/2026-10-24-skills-lab-and-public-repo.md`.
- 2026-10-25: removed — absorbed into `end` 1.25.0.
