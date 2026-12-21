---
name: apex-curate
version: 1.2.4
description: "◇ Polaris — Curate the always-loaded texts of a repo, propose-only. agents: rewrite AGENTS.md as agents.md describes it — operational facts, procedures as pointers, LOCKED lines in a table for the owner. lessons: curate lessons.md per area — select, dedupe, weight, verify. adrs: keep the ADR set small and current — triage, a table the owner signs, then amend, supersede, compact, demote. Use when AGENTS.md grew by sediment, lessons recur, or ADRs turned into diaries. Requires git, python3."
user-invocable: true
auto: true
status: active
lifecycle: one proposal file per run at <repo>/_polaris/state/apex-proposal.md, replaced by the next run; AGENTS.md, lessons.md and the ADR set change only through the owner's PR, on the rows the owner signed
invokes: [critic, architecture]
invoked-by: [human]
io: agents — a repo's AGENTS.md (+ nested) and the skills it names -> a proposal with the full text, a LOCKED table and contradictions; lessons — records/ from every contributor -> itemised edits to lessons.md, per area, weighted and verified; adrs — the ADR folder and architecture's triage -> a proposal table (ADR · verdict · target · reason), then one PR with an old → new number/home mapping
---

# apex-curate

## What it does

Three modes, all propose-only. **agents**: the next text of a repo's AGENTS.md, shaped as
agents.md describes it — operational facts no skill or file already says, no lessons, no
history. **lessons**: the repo's `lessons.md`, the ledger the context pack reads, each lesson
tagged with its area, weighted, verified. **adrs**: the ADR set kept small and current — drift
amended in place, reversals superseded, overlap compacted, sub-ADR choices demoted to the area README.

## When

- An AGENTS.md grew by sediment, or two lines contradict each other or a skill.
- A lesson family recurs with no check yet; `/start` reports the apex over its cap.
- ADRs: on request ("curate the ADRs"), or `architecture doctor` flags `appended` or `long` records.

## Steps

1. **Read** the root AGENTS.md, every nested AGENTS.md, the skills it names, `records/`
   (lessons and `occurrences.jsonl`, from every contributor), `decisions.md` and the last 14
   days of `team/*/sessions/`. Note every `<!-- LOCKED -->` line.
2. **Sort every line** ([structure.md](references/structure.md)): keep · pointer to a skill ·
   merge · one-line rule (story to `records/`) · out · move to a subtree's AGENTS.md.
   *Done when every line has one verdict.*
3. **Lessons never go to AGENTS.md** ([lessons.md](references/lessons.md)): a recurring lesson is
   proposed as a gbrain rule for the owner to approve; itemised edits (add · merge · retire).
4. **ADRs** ([adrs.md](references/adrs.md)): run architecture's `scripts/adr_triage.py <adr-dir>`
   (under `${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/architecture/`), read each flagged record,
   call one verdict per row — keep · amend · supersede · compact with <which> (or drop, if dead) · demote to a
   `Choices:` line in the area README step · move to the area README — with its target. The rules are architecture's
   (`references/writing.md`, ADR 0001); this mode never restates them.
5. **Write the proposal**: for agents, the sections of [structure.md](references/structure.md),
   the four principles last, one topic per line, tag first; for adrs, the table.
6. **Contradictions.** Run `critic` from fresh context on the proposal plus the skills it
   points to; list each with a proposed resolution, decide none. *Done when critic finds no new one.*
7. **Gate.** `python3 mcp/apex_gate_cli.py --file <proposal body> --against <AGENTS.md>`: a
   changed LOCKED line blocks until the owner approves its row (then `POLARIS_APEX_FORCE=1`).
8. **Apply only signed rows.** ADRs: amend in place with no dated note (git records it), never what
   was decided; supersede through `/architecture decide`; compact merges with a provenance note, a
   dead record leaves in a commit (git is the archive); renumber last, `scripts/adr_renumber.py`.

## Output

`<repo>/_polaris/state/apex-proposal.md`: the full proposed text, the LOCKED table, the
contradictions, the change log (lines before → after); for adrs, the table ADR · verdict ·
target · reason. **Next:** STOP — the owner signs; then one PR through `shipol` (adrs: with the
mapping old number → new number or home).

## Where this goes

This skill produces: **review** (the proposal; the change is the owner's PR).

## Not for

- Writing AGENTS.md directly, or a skill's SKILL.md (`writing-for-agents` governs both bodies).
- Recording a lesson (`scripts/lesson_record.py`) or a new decision (`/architecture decide`).
- Triaging an ADR folder without curating it (`/architecture doctor <adr-dir>`).
