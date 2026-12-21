# Beads mode — start, end and week in the Polaris vault

ADR 0002 (the vault repo's `docs/adr/0002-polaris-pm-on-beads-gbrain-and-a-generated-view.md`):
in the vault, work lives in Beads with due dates, goals live on GitHub Projects, and "where we are" is
generated. The session skills stop reading and writing the Markdown state there. Every other repo
keeps the Markdown mode unchanged.

## Which mode

```bash
python3 "$S/start/scripts/pm_mode.py" --root "$ROOT"
```

`PM_MODE=product-beads vault=<V> repo=<R>`: a product repo whose session diary goes to the beads
vault beside it — the `end` rules below with `--root <V> --repo <R>`, and no session-log file, lane
line, handoff or cockpit in the repo (the 2026-12-09 product-repo panels wrote them because step 1
read `PM_MODE=markdown` here).

`PM_MODE=beads` only when `$ROOT/config.yml` carries the line `pm: beads` (the vault marker) and `bd`
answers in `$ROOT`. With the marker set and bd missing or failing it prints `PM_MODE=error
reason=<why>` and exits 2: report the reason and stop the step; the vault never runs the Markdown
steps (they write the retired session files and cockpit), and `checkpoint.sh` stops the same way.
Without the marker it prints `PM_MODE=markdown reason=no marker`: the Markdown steps, unchanged.

## start

Replace the resume set (step 4: weeks file, cockpit priorities and lane, newest session log,
`state/goals.md`) and the signals (step 5) with:

```bash
T="$(mktemp)"; python3 "$S/start/scripts/pm_priorities.py" --root "$ROOT" > "$T" &
python3 "$S/start/scripts/pm_brief.py" --root "$ROOT" --login "$LOGIN"; wait; cat "$T"; rm -f "$T"
```

`pm_priorities.py` is the work order, computed now from Beads and GitHub (founder 2026-12-09: «serve
un sistema di priorità che non si aggiorna in modo statico»): at most 7 lines `<n>. <source id> —
<title> · <why> [<source>]`, waiting on the founder first, then overdue, red CI, ready. `UNKNOWN
<source>: <reason>` names a source that could not be read: say it, never read it as «nothing to do».
It replaces `state/current.md`'s `## Active Priorities`, which nothing writes in this mode. In a
product repo pass the vault (`--root <V>` from `PM_MODE=product-beads`). In the brief it fills the
backlog row (its first three lines, the whole list on request); the other rows map as below.

Lines, in order: `WAITING n` (items on the founder, oldest first), `OVERDUE n` (3 most late), `TOP`
(first 3 ranked ready), `MINE` (your in-progress beads), `LAST` (newest note of your latest session
bead), `NEXT` (next step of the newest checkpoint, with its bead, branch and time), `GIT` (last night's
main-checkout alignment: aligned, archived, skipped and why; `STALE`/`UNKNOWN` when the job did not run;
a skipped main goes in the problem row). The brief's rows
map to them: problem = first WAITING or OVERDUE line; next step = `NEXT` when it is the work being
resumed and its bead and branch still bear it out, else your MINE bead or the first TOP; last
work = LAST. A checkpoint is history and may be another panel's. `PM_ERROR <reason>` → report it as the
problem row; never print an all-clear. `NEXT unreadable` → say so in one line and go on. Steps
1–3, 5 (session open) and 7 are unchanged.

`LANES n` is followed by at most ten one-line lane summaries from the generated cockpit: in-progress
first, then overdue, then the remaining work by due date. `LANES_REST n` is the count hidden from
the brief. Read `polaris_kb/machine/cockpit/cockpit.md` only on demand for the full view; `/start`
never injects that page into the session context. Show the AUDIT counts in the brief, including
unknown sources. Branches and worktrees overlap. Inspect the JSON by repo or bead on demand.
Resume from the latest open lane or epic checkpoint. Recompute ready tasks from the epic DAG.
For history, read `bd history <lane-id> --events --json` and the epic comments.

## Checkpoints and new sessions

Once implementation starts, bind the chosen lane with [end's lane command](../../end/references/lanes.md).
Follow `AGENTS.md` for significant milestones. The phase gate saves on the epic before advancing.
PreCompact saves the bound lane's Git state and last known next step, without closing it.

## end

**Product repos (founder 2026-12-06).** A product repo's session diary goes to the company Beads, never
the repo: committed on its local main it never reached GitHub, and main diverged (one product repo 64
commits, another 17). `python3 "$S/end/scripts/pm_session.py" home --repo-root "$PWD"` prints
`SESSION_HOME=beads vault=<V> repo=<R>` when `$POLARIS_VAULT` or the `_polaris` beside the repo's main
checkout is a beads vault. Then every rule below applies with `--root <V> --repo <R>` on
`pm_session.py note` (bead `session @<login> <day> · <R>`, labels `kind:session`, `repo:<R>`): no
session-log file, no lane line, no handoff, no commit in the repo. `start` reads the last work with
`pm_session.py last --root <V> --login <login> --repo <R>`. `SESSION_HOME=file` keeps the old flow.

- Step 2's log entry becomes a note: `python3 "$S/end/scripts/pm_session.py" note --root "$ROOT"
  --login "$LOGIN" --text "<title> — Done: … · Next: … · Blocker: …" [--bead <the bead you claimed>]`.
  Without `--bead` it lands on today's `session @<login> <date>` bead, created once a day.
- Step 3 uses the Beads lane command in `end/SKILL.md` for every checkpoint and close. Skip step 8 (prune, priorities, recent context), step 9 (handoff file) and the
  session-log file: the claimed bead and its notes are the handoff; the cockpit is generated.
- Steps 4–6 unchanged (lessons, decisions, the checkpoint commit of what you did write). `checkpoint.sh
  prepare` prints `SESSION_HOME=beads`, `SESSION_LOG=none` and `CURRENT=none`: write no session-log
  file and no cockpit line. `checkpoint.sh verify "<title>"` passes only on today's session bead of
  your login and scope (`pm_session.py note` without `--bead`) carrying that title, and fails, with
  the command to write it, when there is none or bd cannot be read: a claimed bead gets its own
  `bd note`, the checkpoint note goes on the session bead. Writing a session-log file to make verify pass is the bug this replaced.
- In the vault, `checkpoint.sh prepare` deletes the stale gitignored `state/current.md` (`COCKPIT=retired
  …`; nothing writes it in this mode and its old priorities misled); the order is `pm_priorities.py`.
  Product repos keep their file.
- Step 7: the log check reads the session-log file, which this mode no longer writes: skip it,
  the checkpoint note on the bead is the record. Never write a file to satisfy it.
- Step 10: `session_commit.sh` with the records you wrote only, then the rake as usual (`session_rake.py
  apply --merge`, then `sync`): it opens the PR for lessons on the vault's local default branch. The
  vault does not set `session.rake_merge`, so report the open PR and land it through the normal gate,
  local CI included. `sync` aligns local main once it has merged; a refusal before that is expected: report it.
- Close the bead of finished work with `bd close <id> -r <sha or PR>`; open work stays claimed.

## week

- Forward: no `weeks/` file, no `state/todos.md`. Show the week from Beads:
  `bd list --overdue` then `bd list --status open --due-before <next Monday>` (ranked by due), and the
  goals past or near their Target date from the brief. New work goes through
  `python3 "$ROOT/scripts/pm.py" add "<title>" --due <date> --epic <owner/repo#N>`.
- Report: beads closed in the window, `bd list --all --closed-after <Sunday> --closed-before <next
  Sunday>`, next to the merged PRs; the report file is still written under `team/$LOGIN/reports/`.

## Scope-issue repos

A repo whose `_polaris/config.yml` says `lanes: scope-issue` has no lane bead: its open lanes are the rows
`_polaris/lanes/*.md` on `origin/main` (`git show origin/main:_polaris/lanes/<lane>.md`); the handoff of a
closed one is the last `polaris-lane` comment on its scope issue; the session log is Markdown in the repo
(`end` → `references/lanes.md`, Scope-issue repos).

## Automatic resume (decision 2026-12-20)

`/start` is no longer needed to resume. A SessionStart hook — Claude Code and Codex, wired by
`scripts/install_pm_guard.py --session-start` — runs `scripts/lane_brief.py --hook`: it resolves the
vault (`pm_session.vault_root`), finds the open `kind:lane` bead whose `metadata.worktree` is this
checkout (else whose `metadata.branch` is this branch in this repo), and prints about 250 tokens.
It shows the title, status, PRs, `next`, `last_decision` and close reason, a description only when it says something
other than `next`, the newest checkpoint's next when it differs, the notes' tail and the last two
plain comments. Then come the `bd remember` memories whose key names the lane or repo, in about a second,
no `pm_priorities.py`. No worktree path, no footer, no checkpoint JSON (slice 8, measured noise). No lane: one line
naming `pm_priorities.py`. It also starts `hooks/session_maintenance.py` detached (fast-forward the
vault's main, prune hook scratch older than 7 days once a day) and reports once any lesson that could
not be pushed. The shape won a measured bake-off:
`docs/modules/polaris-harness/audits/2026-12-20-session-resume-bakeoff/`. Reprint it with
`python3 scripts/lane_brief.py --cwd .` (or `--bead <id>`).
