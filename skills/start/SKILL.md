---
name: start
description: ◇ Polaris — resume the current objective from the latest local handoff, without changing tracked work, the session that end checkpoints and closes; first use also provisions your own team path. Use at session start or on "start / resume / where were we". Not a status view. Requires git and python3, plus gh for Beads and first use.
version: 1.37.1
user-invocable: true
status: active
lifecycle: profile + weekly focus + the board's current cycle (else the cockpit) + newest session log → one resume brief for the session that end checkpoints and closes
invokes: []
invoked-by: human, hook
io: a checkout with a Polaris contract → the resume brief (Resume, Remember, Signals)
---

# start

## What it does

Restores the smallest local context needed to continue: branch, this week's outcome, the latest
handoff, one blocker, the next action. In Beads mode it refreshes the generated cockpit from Git, Beads and GitHub.
Markdown mode reads local files only. `end` checkpoints and closes the session it resumes. A SessionStart hook already resumed the lane (`scripts/lane_brief.py`, `references/beads-mode.md`): this is the fuller brief, on demand.

## When

- A session begins, or "start / resume / where were we".
- First use in a repository: it also provisions your own `team/<login>/` path.

## Steps

1. `git rev-parse --abbrev-ref HEAD`; not a git checkout → stop.
2. `eval "$("${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/resume_paths.sh")"` sets
   `MAIN_WT ROOT LOGIN CURRENT RADAR`; non-zero → print its message and stop, never guess a path.
3. First use (`$ROOT/team/$LOGIN/profile.yml` absent): provision only your own path and the team
   settings — commands in `references/first-use.md`. Then, every run, the identity gate:
   `grep -q "^github: $LOGIN$" "$ROOT/team/$LOGIN/profile.yml" || { echo "STOP: profile github: does not match $LOGIN"; exit 1; }`
   Mode: `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/pm_mode.py" --root "$ROOT"`;
   `PM_MODE=beads` (the vault) → steps 4 and 5 become `pm_priorities.py` + `pm_brief.py` (`references/beads-mode.md`); `PM_MODE=error` → stop.
   Product repo: `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/end/scripts/pm_session.py" home --repo-root "$PWD"`
   → `SESSION_HOME=beads vault=<V> repo=<R>`: run `pm_session.py last --root <V> --login "$LOGIN" --repo <R>` and `pm_brief.py --root <V> --login "$LOGIN" --product-root "$MAIN_WT" --product-repo <R>` for local phases and lanes.
4. Read only the resume set, in order (`references/resume-set.md`): the profile (`language:`,
   `voice:` → `references/voice.md`); `team/$LOGIN/weeks/$(date +%G-W%V).md`; `$CURRENT`'s
   `## Active Priorities` and your `## Open` line; `$DIARY` (the newest session diary);
   `state/goals.md` (older than 30 days → ask once if it is current); the last 5 `decisions.md`
   entries; the radar `[ "$RADAR" = none ] || python3 "$RADAR"`.
5. Signals: `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/brief_signals.py" --root "$ROOT" --current "$CURRENT" --login "$LOGIN" --main-wt "$MAIN_WT"`
   — each line describes itself; where each goes: `references/resume-set.md`. The cycle: `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/board_cycle.py" --repo-root "$PWD"`
   → `CYCLE`, `STORY`, `SCOPE` lines from a board with Tipo and Ciclo, else `BOARD none reason=…`; then `PENDING` lines; then `…/start/scripts/prossimi_passi.py`, each PR's «Prossimo passo»: lead the brief with them and with the newest session diary of step 4 (two sources: the diary file for planning sessions without a PR, the PR body for code work).
6. Context: `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/start/scripts/gbrain_context.py" --repo-root "$PWD"`
   prints gbrain's `context_pack` cards for the repo, then the founder's calls of the last 48h (`list_pages`
   on `kb` `human/calls/` by the call's `date`: date, title, `kb:<slug>`), or `UNKNOWN gbrain…: <reason>`;
   exit 0. Its read-only key cannot read `clienti`: the key is the fence (ADR 0003). Feeds the last-work and problem rows.
7. The local branch differs from this week's file's branch → stop with the exact mismatch.

Session history is not read here; for "what did we decide about X", ask the agent memory
(`ai-memory-retrieval`), skipped if absent. Polaris's own ContextPack stays retired (ADR 0003).

## Output

A brief a human reads in ten seconds: plain words in the profile's `language:`, no code fence, one
header line, one two-column table of at most five rows (where you are · last work · problem ·
next step · backlog counts), then at most one question. Script lines are translated, never dumped:
no signal code, no session id; they print verbatim only on request. Rows, inputs and a worked
example: `references/brief.md`. `PENDING` lines come first: each story step or proposed change waiting, and on whom. A `CYCLE` answer replaces the cockpit view: the stories In ciclo, their scopes, owner and status. `BOARD none` → the Beads audit counts and up to ten lanes, in-progress and overdue first.
Keep the full page on disk. When work is requested, bind the selected Beads lane before editing (`references/beads-mode.md`; with `lanes: scope-issue`, the rows `_polaris/lanes/*.md` on `origin/main` instead).

## Where this goes

This skill produces: **none (the brief is an answer)**.

## Not for

- A repository or portfolio view, open PRs, health → `status`.
- Saving progress or closing the session → `end` (`/end checkpoint` keeps it open).
- Running again after a compaction, or the bare lane resume: the SessionStart hook printed it.
