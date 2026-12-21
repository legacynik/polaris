# Changelog — apex-curate

## 1.2.4 — 2026-12-21

- The lesson consolidator scripts are deleted (nothing scheduled them); the lessons mode curates by reading `records/`, and a surviving lesson becomes a gbrain rule.

## 1.2.3 — 2026-12-18

- ADR curation runs on request; `week`, which used to trigger it, is retired.

## 1.2.2 — 2026-12-10

- The ContextPack and polmem are retired (ADR 0003): the lessons reference points at `records/lessons/`
  and the consolidator, not the pack's lessons layer; the git pre-commit hook now runs this skill's own
  `mcp/apex_gate_cli.py`.

## 1.2.1 — 2026-11-25

- Points at `shipol` (was `ship`): the Polaris door was renamed to stop colliding with the host's /ship. Behaviour unchanged.

## 1.2.0 — 2026-10-30

- `adrs`: a choice below the ADR bar is demoted to a `Choices:` line in the area README step that
  uses it, never a `decisions.md` ledger line (vault ADR 0001, founder 2026-10-30; architecture 1.7.0).

## 1.1.0 — 2026-10-27

- Third mode, `adrs` (founder, 2026-10-27): ADRs are loaded context like AGENTS.md and lessons, so
  the set is kept small and current the ratel way. Runs architecture's read-only
  `scripts/adr_triage.py`, reads each flagged record, writes a proposal table (ADR · verdict ·
  target · reason) with one of architecture's six verdicts per row, and stops for the owner's
  signature. On signed rows only: amend in place (never what was decided), supersede through
  `/architecture decide` (linked both ways), compact (merge, provenance note, git is the
  archive), demote to `decisions.md` lines, move today's-state prose to the area README. One PR
  with the mapping old number → new number or home. The rules stay in architecture
  (`references/writing.md`, ADR 0001); `references/adrs.md` points to them, never restates them.
- `references/adrs.md` is rigid only where a command checks (triage, renumber, the re-check); the
  verdicts get a goal, one criterion ("would an agent loading only this record act correctly on
  today's system?") and the traps, not a checklist (founder, 2026-10-27: heavy structure
  castrates the model's judgment).
- New `scripts/adr_renumber.py` (stdlib, `--selfcheck`, `tests/test_adr_renumber.py`): applies a
  signed renumbering map in one pass — renames files, `# N.` titles, every `ADR-NNNN` and file
  link in all `*.md` — so a permutation (12→7 while 7→4) never chains; dry run by default,
  refuses a map that would overwrite a record that stays.
- First `eval/`: 9 trigger cases (5 should, 4 should-not) and 3 lift checks for the new mode.
  Lift (`claude-code`, sonnet, n=3, judge sonnet): v1.0.0 with 0/3 · without 0/3 in two runs
  (`lift-before-v100-run1/2.json`); v1.1.0 with 2/3 · without 0/3, lift +0.67
  (`lift-after-v110.json`). c02 (apply a signed compaction) stays noisy: it passed in one of three
  after-runs. Rulers fixed once, before the final runs and on both arms: c01 now hands the arm the
  triage rows (a tool-less arm cannot read 97 files, and the skill rightly refused to invent
  verdicts); c03 puts the drift and the reversal in two records, since amending a record that is
  being superseded is moot. Two skill fixes came from the misses: amend carries no dated note
  (git records it), and a dead record is a drop (a compaction of one).
- Description changed: "the two always-reached texts" → "the always-loaded texts", the `adrs`
  mode added, the four-principles clause dropped to stay under 500 characters.
  `invokes` gains `architecture` (architecture 1.6.1 declares it back).

## 1.0.0 — 2026-10-26

- Rewritten in the 60-line form. The proposal follows agents.md (sections, nested files, closest
  wins) and ends with the four working principles (think first, simplicity, surgical,
  verifiable), adapted: ask only when the answer changes the outcome.
- Every line gets a verdict: keep · pointer to the skill that runs the procedure · merge (one
  topic, one line, tag first) · one-line rule from an incident · out · routed to a nested file.
- LOCKED lines: no longer frozen forever — each gets a row in a table the owner approves; the
  existing `apex_gate` still blocks any LOCKED change without `POLARIS_APEX_FORCE=1`.
- Two modes. `agents`: AGENTS.md stays operational — no lessons, no history. `lessons`: curates
  `lessons.md`, the ledger the context pack's lessons layer already reads, so an agent receives
  only its area's lessons: selected from `records/` of every contributor when the family recurs
  or cost an incident, deduplicated and superseded through `lesson_consolidate.py`, weighted
  (occurrences, incident, last seen), verified against a commit, retired once a check holds
  them; itemised edits, never a whole-file rewrite (founder, 2026-10-26).
- `critic` from fresh context lists contradictions; none is resolved without the owner.
- Dropped: routing to `.claude/rules/` (Claude Code only; nested AGENTS.md works on every
  harness), the 200-line cap as the goal, the `project.md`/`context.md` staleness pass.

## 0.1.0 — 2026-10-24

- Imported into polaris-os `skills-suite/` from `~/.agents/skills/pol-apex-curate` (never versioned in git before).
- Renamed from `pol-apex-curate` to `apex-curate` (plain names, "Polaris" in the description); directory, `name:`, chain fields, body references, scripts and tests follow.
- Version bump: minor (rename), from unversioned. Plan: `docs/modules/polaris-harness/plans/open/2026-10-24-skills-lab-and-public-repo.md`.
