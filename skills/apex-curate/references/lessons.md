---
title: lessons — apex-curate
description: Mode lessons — curate the repo's lessons.md, the ledger the context pack reads: select from records/, deduplicate, weight, verify, itemised edits only.
status: active
---

# Mode lessons

AGENTS.md is read on every turn; a repository context file that grows with lessons costs tokens
on every task and rarely changes the outcome. A lesson belongs where it is read only when it
matters: a lesson is a record under `records/lessons/` (written by `scripts/lesson_record.py`),
found by search when its area is being worked on, and a `verified_against:` that resolves to a
commit is what makes it more than a note.

## Source

`records/lessons/` and `records/occurrences.jsonl`, from every contributor — written only by
`scripts/lesson_record.py`. Nothing is curated from chat, memory or a session log directly.

## Steps

1. **Select.** A lesson enters `lessons.md` when its family recurs (two or more occurrences) or
   it cost an incident. A one-off stays in `records/` until it recurs.
2. **Deduplicate and supersede** by reading the records: twins merge into one; a lesson a later
   one contradicts is retired with a tombstone naming its successor, never deleted.
3. **Weight** each lesson: `occurrences`, `incident: yes|no`, `last_seen`; heaviest first.
4. **Verify**: name the commit that shows the lesson still describes the code. Unverified stays unverified.
5. **Retire a lesson that has its check**: when a test, hook or gate now catches it, the block
   names the check and leaves the pack — the check holds the lesson.
6. **Edit by item, never by rewrite**: each run proposes a list of `add · merge · retire ·
   reweigh` edits against the current file. A whole-file rewrite loses detail run after run.

## A block

```markdown
## <one-line rule>
area: <area from the area map>
family: <family from records/families.md>
occurrences: <n> · incident: yes|no · last_seen: YYYY-MM-DD
records: <record ids>
verified_against: <commit>
<two or three lines: when it applies and what to do instead>
```

## Check

The owner approves each edit; the operative form of a surviving lesson is a gbrain rule (`gbrain rules`).
