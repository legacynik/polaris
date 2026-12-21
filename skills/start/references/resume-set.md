---
title: start — the resume set and the signals
description: Step 3 of the pre-form start body, kept verbatim: what is read, in which order, and how each signal line is placed in the brief.
status: active
---

## Step 3 — Read only the resume set

Read these local files, in order:

1. `$ROOT/team/$LOGIN/profile.yml` — already read in Step 2b for voice and language; here take only the
   assignment fields needed for the brief.
2. `$ROOT/team/$LOGIN/weeks/$(date +%G-W%V).md` — outcome, branch, blocker, next proof. This is
   the contributor's own focus: brief it as active work, never as something
   awaiting permission. A `lead_review:` reorder is priority information; only a **red** item
   waiting on its **named** approver is blocked. Absent file, say there is no current weekly plan;
   that never blocks urgent or clearly-owned work.
3. `$CURRENT` if present — the numbered `## Active Priorities`, then only the `## Open` item for
   this branch or contributor. It is the repo's ONE cockpit and a pointer, not session history:
   never rewrite it from `start`, and never look for a second one beside it.
4. `$DIARY` from `resume_paths.sh`, the newest file in `$ROOT/team/$LOGIN/sessions/` (one per session,
   old daily files included) — its handoff and concrete next action. Do not scan `team/*/sessions/`.
4b. `$ROOT/state/goals.md` if present — the goals the briefing anchors to. If empty or stale (>30 days
   untouched), ask once: "Are the goals still current?". (Origin property; also mandated by the
   founder's global agent rules.)
4c. `$ROOT/decisions.md` — the LAST 5 entries only, for continuity (what was just decided shapes
   today's work). Never the whole file.
5. **Handoff radar** — `[ "$RADAR" = none ] || python3 "$RADAR"`. Read-only, this repo only.
   It surfaces the handoffs main cannot see: stray per-worktree `state/current.md`, session logs
   on unmerged branches, uncommitted logs in worktrees. Count any ⚠ rows in the
   Problem row of the brief — with parallel panels that is the context that goes missing.
   `RADAR=none` → inline fallback: `git worktree list` to flag a stray `state/current.md` in an
   extra worktree, and
   `git log --all --not main --since='14 days ago' --oneline -- '*sessions/*.md' | head -5`.
6. **The signals this repo already produces (ALWAYS)** — read-only, under a second:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/brief_signals.py" \
     --root "$ROOT" --current "$CURRENT" --login "$LOGIN" --main-wt "$MAIN_WT"
   ```

   Each line is self-describing: read it. Never ask which area. Todos and `RECENT` feed the Last work row;
   `PRIORITIES_STALE`/`DRIFT`/`SECTIONS_MISSING` feed the Problem row in plain words — a stale order
   is named, never briefed as today's priorities; `FOLLOWUP_DUE`/`ISSUES_UNLABELLED`/`SPOOL_LEGACY`/
   `COCKPIT_REWRITE` become counts in the Backlog row.
   `QUEUE:`/`QUEUE_MORE:`/`QUEUE_ASK:` (from `## Coda founder`) follow the table as bullets.
   `COCKPIT_REWRITE` = the cockpit is due for a rewrite: name it, never rewrite here.

Do not read lessons, `.wiki/hot.md`, or unrelated files speculatively. Memory is not
current state and recall is never mandatory at session start.

Compare the local branch from Step 1 with the current plan's branch. If both are present and differ,
stop with the exact mismatch. This is a local safety gate, not a reason to fetch.

## Step 4 — Render the resume brief

The shape, the five rows and an example live in `references/brief.md`. The signal lines above are
inputs to translate into those rows, never printed verbatim unless the user asks for them.
If the plan and handoff disagree, name the mismatch in the Problem row; do not invent a
reconciliation. Implementation still requires an explicit user request.
