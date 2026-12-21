---
title: structure — apex-curate
description: The shape of the proposed AGENTS.md (agents.md sections, the four principles), the verdict for each kind of line, and the LOCKED table.
status: active
---

# The shape of an AGENTS.md

agents.md: a README for agents. The README stays for people; AGENTS.md carries what an agent
needs to work in this repo. The closest AGENTS.md to the edited file wins; nested files carry
their subtree and the root never repeats them. A prompt from the person in chat overrides all.

## Sections, in this order

| Section | Holds | Never holds |
|---|---|---|
| Project overview | what the product is, the areas, where the docs live (`CONTEXT.md`, `ARCHITECTURE.md`, `DOMAIN.md`, `docs/<areas>/`) | history, incidents, roadmap |
| Setup and commands | how to install, run, test and lint, or a pointer to the nested AGENTS.md that says it | commands a nested file already lists |
| Testing instructions | facts a skill cannot know: which database tests run against, shared environments and their lock, how a served build is recognised | how to run a real-test (that is `real-testing`) |
| PR and merge | "every merge goes through `/shipol`"; repo-specific merge conditions (flags, dark launches) | the sequence of a PR (that is `shipol`) |
| Security | customer data, secrets and where they live, production access | a secret's value |
| Skills | one line: every request starts from the skill of its case; `base-workflow` routes | a copy of any skill's rules |
| How the agent works | the four principles below, verbatim | variations of them elsewhere in the file |

Add a section only when a fact fits none of these. Each line starts with a topic tag
(`[real-test]`, `[merge]`, `[deploy]`, `[data]`, …); two lines with one tag are one line.

## How the agent works — the core section

```markdown
## How the agent works
- **Think first.** State your assumptions and the open choice before writing; ask only when the
  answer changes the outcome, otherwise pick the default and say which.
- **Simplicity.** The smallest change that solves the request; nothing speculative.
- **Surgical.** Every changed line traces to the request; clean up only your own mess.
- **Verifiable.** Turn the task into a check that can fail — a test seen red first — and loop until it passes.
```

Lines elsewhere in the file that restate one of these are proposed out, with the principle
named in the change log.

## Verdict per line

| The line is… | Verdict |
|---|---|
| a fact only this repo knows (a URL, a workflow name, a tenant id, a domain boundary) | **keep**, under its section |
| how to do something a skill does (real-test, ship, plan, review, record a lesson) | **pointer**: "Before the merge: `/shipol`." plus the repo facts that skill needs |
| the same topic as another line | **merge** into one line under one tag |
| the story of an incident | **one-line rule** that the incident taught; the story goes to `records/` through `lesson_record.py` if it is not there |
| a restatement of a core principle or a general good practice | **out** |
| true only under one subtree (`frontend/`, `backend/`) | **routed** to that subtree's AGENTS.md |
| stale (names a file, script, skill or flag that no longer exists) | **out**, with what replaced it |

Lessons: a family that recurs (`records/occurrences.jsonl`) or that cost an incident, with no
test, hook or gate that catches it yet, earns one line under its tag. When its check lands, the
line leaves: the check holds the lesson.

## The LOCKED table

Every `<!-- LOCKED -->` line of today's file gets one row:

| LOCKED line (first 80 chars) | Verdict | Where it goes | Why |
|---|---|---|---|

Verdicts: kept · merged into `[tag]` · pointer to `/skill` · routed to `<subtree>/AGENTS.md` ·
removed. Nothing in the table is applied until the owner approves its row. A line the owner
keeps stays LOCKED; a removed one is applied on the owner's PR with `POLARIS_APEX_FORCE=1`,
which `apex_gate_cli.py` requires for any LOCKED change.
