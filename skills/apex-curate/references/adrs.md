---
title: adrs — apex-curate
description: Mode adrs — keep a repo's ADR set small and current: triage, a proposal table the owner signs, then apply only the signed rows in one PR.
status: active
---

# Mode adrs

**Goal.** ADRs are context an agent loads, like AGENTS.md and `lessons.md`. After a run, every
record in `docs/adr/` states a decision that holds today, once, in one or two pages — and nothing
an agent reads there misleads it. The rules (what earns an ADR, the format, amend · supersede ·
compact) are architecture's: `architecture/references/writing.md` and ADR 0001. Don't restate
them; apply them with judgment.

## Fixed: the commands

- **Triage**, read-only, before any judgment:
  `python3 "${CLAUDE_PLUGIN_ROOT:-$HOME/.agents}/skills/architecture/scripts/adr_triage.py" docs/adr`
- **Renumber**, last, after every merge is committed:
  `python3 scripts/adr_renumber.py --map 12:7,19:7,7:4` prints the plan; `--apply` renames the
  files and rewrites every `ADR-NNNN` and file link in all `*.md` in one pass.
- **Check**: the triage again (no `appended` row left) and no reference to a number that no
  longer exists.

## Judgment: the verdicts

Read the flagged records, and the code they name. The criterion for each record: *would an agent
loading only this record act correctly on today's system?* If yes, keep. If not, the cheapest
change that makes it yes — amend, supersede, compact (or drop, if dead), demote to a
`Choices:` line in the area README step, move today's flow to the area README. Write one row per record you would
change — ADR · verdict · target (merged-into, the `Choices:` line text, the README section) · reason
— in `<repo>/_polaris/state/apex-proposal.md`, then stop. Nothing changes before the owner signs.

## Traps

- **An amendment that changes the decision** is a supersede in disguise. Amend carries no dated
  note either: the commit records it.
- **Amending a record you are superseding** is wasted work; the new ADR states today's facts.
- **Merging by title.** Two records about "cache" may decide different things; merge only what
  decides the same thing, and the survivor states it as it holds today, with a provenance note
  (`> Compacted <date> from ADR-0012, ADR-0019. History: git log --follow -- docs/adr/`).
- **Losing the why.** A diary ADR's appended updates often carry real decisions below the bar:
  each becomes a `Choices:` line in its area README before the record shrinks.
- **An `archive/` folder.** Git is the archive; a dropped record leaves in a commit, and links to
  it point to what replaced it.
- **Renumbering before merging**, or by hand: chained replacements corrupt a permutation.

## Output

The proposal table first. After the signature, one PR: the moves, triage before → after, and the
mapping **old number → new number or new home** (README section, dropped).
