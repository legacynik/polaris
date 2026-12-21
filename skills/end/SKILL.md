---
name: end
description: ◇ Polaris — save the session, as a checkpoint or as the close. Every call logs the session and upserts its lane, records lessons, lists decisions with their homes and commits pathspec-only; the close also prunes against git and the tracker and leaves a handoff only while the lane has open work. Use on "checkpoint / save progress / salva", after a blocker, or on "wrap up / end session". Requires git, python3 and bd (Beads); gh to prune; issue-contract for follow-ups.
version: 1.47.2
user-invocable: true
status: active
lifecycle: session work → every call, one session-log entry + one lane record upserted → at the close, the lane closes only on live merged-PR proof and a handoff remains only while work is open → committed on the current branch, raked to the default branch by a docs PR the same day, read by the next start
invokes: [git-power]
invoked-by: human
io: the session's changes + mode (checkpoint, or close by default) → one session-log entry, one cockpit lane line, lesson records and follow-ups routed through issue-contract, the decisions listed with their homes, a pathspec-only commit; at the close also the pruned cockpit, handoff/<date>.md unless the lane is closed, a three-bullet summary
---

# end
## What it does

Saves the session; optional, nothing depends on it (the lane bead resumes at SessionStart, lessons push
themselves: `references/lanes.md`; `hooks/session_diary_hook.py` adds an «auto» diary entry at SessionEnd). Every call logs an entry and rewrites your lane line; the close also prunes the cockpit against proof and hands off only open work.

## When

- **Checkpoint**, the session stays open: "checkpoint / save progress / salva", `/end checkpoint`, automatically after a verified milestone, before context exhaustion, at a blocker or a change of direction. Skip a phase already saved by the gate.
- **Close**, the default for a bare `/end`: stopping work, before a pause, "wrap up / end session".

## Steps

1. Every call: `export POLARIS_SID=<your session id>` (names this session's diary, `<date>-<HHMM>-<sid8>.md`); `git rev-parse --abbrev-ref HEAD && git status --short`; `eval "$("${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/resume_paths.sh")"`;
   `S="${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills"` (a missing script is one degradation line). Checkpoint:
   `"$S/end/scripts/checkpoint.sh" prepare` (non-zero → stop, never guess a path). Close: sweep strays,
   classify the lane, `bash "$S/end/scripts/lane_phase.sh" "$PWD"` (`references/close.md`).
   `python3 "$S/start/scripts/pm_mode.py" --root "$ROOT"` → `PM_MODE=beads` (vault): log via `pm_session.py`, verify reads the note, skip 7–9 (`$S/start/references/beads-mode.md`); `PM_MODE=product-beads vault=<V> repo=<R>`: the same, with `--root <V> --repo <R>`, nothing written in the repo; `PM_MODE=error` (exit 2): report it and stop, never the Markdown steps.
2. Append `## HH:MM — <title> · wt: <wt> · branch: <branch>` (close: `session end · <title>`) with six
   fields — Done (proof) · In progress · Next (close: Next session) · Blocker · Key context · Files
   (`path · symbol · why`); empty is `none`, SHAs from `git log`. Then `checkpoint.sh harvest-slice`, `harvest-done` (`references/checkpoint.md`).
3. Upsert this active session's stable lane, then refresh the generated cockpit. Markdown and Beads
   commands, identity rules, close proof, history and `lanes: scope-issue` (no bead): `references/lanes.md`.
4. Lessons, every call, checkpoint included: a mistake, loop or owner correction since the last entry →
   `python3 "$ROOT/scripts/lesson_record.py" add --title "<mistake → rule>" --family … --area … --body-file …`
   (else the declared vault's), `- Lesson: <printed id>`; none → `- Lesson: none`. (PR body `Lezione [family]: …` lines record at PR open.) A follow-up goes
   through `issue-contract` `route.py`, never `bd create` (a check is no follow-up); a product or
   business question for a person is one line of the summary, never a bead.
5. Decisions: `end` writes none. List each with its home (DEC id, `decisions.md` title, `issue:<repo>#<n>`); no home → `/architecture decide` now (hand-written ADR/DEC is refused).
6. Checkpoint stops here: `"$S/end/scripts/checkpoint.sh" commit <exact paths written now>`, `verify "<title>"`
   (same `POLARIS_SID`, exit 0).
7. Close only. Gates, a refusal stops `end` and says what to do: `c="$S/end/scripts/checkpoint.sh"; export POLARIS_SID=<id>;
   "$c" close-gate || exit 1`; its `CLOSE_GATE=` line (the diary, or «nothing to record») goes in the end record.
8. Prune: `python3 "$S/end/scripts/prune_threads.py" "$CURRENT" --owner "$LOGIN" --now "$(date +%F)"`, then
   `--apply --log … --todos …`; PROVEN and DEAD leave, one BLOCKED stops (exit 2), resolve every
   `STALE=`. Then `state_priorities.py set` (≤ 7 lines) and one `recent_context.py` line.
9. Handoff `team/$LOGIN/handoff/$(date +%F).md` (census, open PRs without a reason) only while the lane
   is open. Closed = `lane_phase.sh` printed `READY_FINALIZE` and In progress, Next session and Blocker
   are `none` → no handoff file. Any other answer (KEEP, no remote, refused) writes it.
10. Land: `"$S/end/scripts/session_commit.sh" --end <log> <handoff if written> <lane row> <week file> <records written>`;
    a vault record is committed in the vault, on its default branch; exit 2 names a declared exception — say it. `git status --short`: no Polaris path. Never `--no-verify`.
    Rake: `python3 "$S/end/scripts/session_rake.py" apply --merge`, then `sync`; exit 1 → say why (`references/close.md`, Step 5b). Then `"$c" verify "<title>"`: the close is done only when it and every step exited 0.
11. **Close only, unasked: clear the desk** — worktrees, branches, PRs, stray records, tasks, dated beads (`references/close.md` Step 6).

## Output

Checkpoint: one line, `Checkpointed: <what>`. Close: three bullets — shipped, open (bead id each), next — then what was
written (lessons, routed follow-ups, questions for a person, each decision with its home, the handoff or `no handoff — lane closed`), refusals verbatim; a non-zero step makes the first line `NOT closed — <step>: <refusal>`.

**Next:** checkpoint → keep working; open work → `start` next session; closed lane → STOP — nothing to do.

## Where this goes

This skill produces: **none (the session log, cockpit and handoff live under `team/` and `state/`; decisions are written by `architecture`)**.

## Not for

- Resuming (`start`), a status view (`status`).
- Writing a decision record (`architecture`); closing a plan file or a Beads epic (`plan close`, from `shipol`).
- Pushing or merging anything but its own `chore/sessions-<login>-<date>` rake PR; deleting branches; the tracker.
