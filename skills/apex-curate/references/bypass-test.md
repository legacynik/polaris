---
title: bypass-test — apex-curate
description: The ways the curation gets skipped or faked, and what refuses each.
status: active
---

# Bypass cases

## B1 — a LOCKED line disappears in the rewrite

Refused by `mcp/apex_gate_cli.py --file <proposal> --against <AGENTS.md>`: exit 1, "LOCKED rule(s)
removed/modified", unless `POLARIS_APEX_FORCE=1` — set only on the owner's PR, after the owner
approved that row of the LOCKED table.

## B2 — the skill writes AGENTS.md itself

Out of contract: the output is `_polaris/state/apex-proposal.md`; the AGENTS.md change is the
owner's PR through `shipol`, where the gate above runs again on the staged file.

## B3 — a contradiction resolved silently

The proposal lists every contradiction `critic` found with a proposed resolution; a rewrite that
drops one side of a contradiction without a row in that list is a defect the owner sends back.

## B4 — a lesson copied in because it exists

A lesson line needs a recurring family or an incident, and no check catching it yet; the change
log names the family and its occurrence count for each lesson line it adds.
