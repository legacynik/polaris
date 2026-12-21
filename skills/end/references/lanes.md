---
title: end lane checkpoint
status: active
---

# Lane checkpoint

Every active work session records the same stable lane key after its session note.

Markdown mode rewrites its line in place:

```bash
printf '%s\n' "- \`<lane-key>\` (<repo>) — branch \`<branch>\`; <state> · since <date>" |
  python3 "$S/end/scripts/state_upsert.py" thread "$CURRENT" --owner "$LOGIN" --now "$(date +%F)"
```

Either Beads mode upserts one generated-cockpit record:

```bash
python3 "$S/end/scripts/pm_session.py" lane --root "$VAULT" --worktree "$PWD" \
  --repo <repo-slug> --lane <lane-key> --title "<work>" --branch "<branch>" \
  --prs "#12,#13" --next "<one next step>" [--due YYYY-MM-DD] [--close]
python3 "$VAULT/scripts/pm_view.py" --repo "$VAULT" --page
```

`VAULT=$ROOT` in vault mode. Omit `--branch` to use Git's current branch; an explicit mismatch is
refused. PRs are unioned with the existing set. Repository aliases reuse a lane only when the
vault's `repo_path` resolves both names to the same Git checkout. Unrelated repositories may use
the same lane key and never update each other.

Bind the selected lane when work begins and refresh its next step at a verified milestone or
before context exhaustion. Use the actual harness session ID in `POLARIS_SID` if it differs from
`CLAUDE_CODE_SESSION_ID` or `CODEX_THREAD_ID`. Never manufacture an ID. The phase gate already
checkpoints the open epic. Skip a duplicate manual save.

The lane command refuses a session checkpoint when none of those IDs is available. Recovery and
inventory tools that intentionally update another session's lane use `--no-session-bind`; this
preserves any existing binding and never assigns the caller's session.

## Scope-issue repos

A repo whose `_polaris/config.yml` carries `lanes: scope-issue` (and `tracker.github_repo`) keeps one
record per lane: its scope issue, plus one row on main. No `kind:lane` bead, in the vault or the repo.

```bash
git push -u origin HEAD          # a WIP commit is fine: no work stays only on this machine
python3 "$S/end/scripts/pm_session.py" lane --worktree "$PWD" --repo <repo-slug> --lane <lane-key> \
  --title "<why>" --issue <N> --login "$LOGIN" --done "<PRs, merge shas>" \
  --data "<committed paths, or none>" --left "<where it stopped>" --next "<one next step>" [--close]
```

It refuses (exit 2, nothing written) without today's session log, with uncommitted or unpushed code,
or a `--data` path not committed at HEAD. Lists, ids and numbers the next session needs go in a
committed file under `_polaris/lanes/<lane-key>/`, never only in a transcript (`.lane/` is refused by
a product repo's pre-push classifier; `_polaris/**` is classified and docs-only). Without `--close` it
writes `_polaris/lanes/<lane-key>.md`; with `--close` it posts the handoff on the scope issue and
deletes the row. Commit the row with the log (step 10): `session_rake.py apply` lands both on main
through the docs-only PR whether or not the lane merges. `session_rake.py sweep`, run by the PM at
its close or daily, lands the logs and rows a stopped panel left uncommitted in its worktree.

Install the fallback once per local harness from the vault with
`python3 scripts/install_pm_guard.py --precompact --settings <settings-file>` for
`~/.codex/hooks.json` or `~/.claude/settings.json`. Review the hook in Codex with `/hooks`.
It saves Git metadata and the lane's recorded next step only on a unique session, checkout
and branch match; in a scope-issue repo it only refreshes the row's head in the worktree. It never reads transcripts, commits, or closes work.

The update stores the verified worktree, branch and HEAD. Beads history retains prior values for
the `/end` and `/start` retrospective: `bd history <lane-id> --events --json`. `--close` keeps the lane open unless
every recorded PR is live `MERGED`; open, unmerged, unknown or mixed truth never closes it.

## `/end` is optional (decision 2026-12-20)

The lane bead (notes, metadata, comments) is the only session memory. Nothing depends on `/end`:
the Stop hook writes `metadata.last_decision` ("X — because Y (who, date)") on the lane bound to the
session when the user picks among offered options or the agent writes `Decision: X — because Y`;
PreCompact writes a one-line `polaris-checkpoint:` comment (event, branch, doing, next, decision,
blocker, links) only when `next` or the decision changed; the SessionStart hook
(`scripts/lane_brief.py`) prints the lane back, `lesson_record.py` commits and pushes each lesson
(a product lesson goes to the product repo with `--product`), and `hooks/session_maintenance.py`
prunes the stop hook's scratch after 7 days. Run `/end` to leave a richer note or close the lane.
`pm_session.bound_lane` is the one rule PreCompact and the Stop hook share. Writes resolve the vault through `pm_session.vault_root` (POLARIS_VAULT, the main
checkout with a database, `~/.polaris/vault`), never a clone's worktree.
