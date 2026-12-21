---
title: base-workflow — bypass-test (DESIGNED, PARTLY EXECUTED)
description: The ways around the router, and what catches each. The router owns no gate of its own; a rule it once restated is caught by the skill that owns it, or not at all.
status: draft
---

# Bypass-test — base-workflow

The router names the next step; every gate belongs to the skill it names. The last column says
what catches each bypass, without rounding up.

| bypass | caught by | must |
|---|---|---|
| an entry point invokes another entry point instead of the router naming it | `validate_suite.py` cycle rule (`_standard/cycle_rules.py`, `entry_point_calls`) | exit 1 naming the skill, the file and the line |
| a rule restated here or in a step that does not own it | `validate_suite.py` cycle rule (`duplicate_rules`, ≥ 12 shared words) | exit 1 naming both files; a paraphrase below the threshold is **NOT CAUGHT** |
| the wrong skill for the case (an idea sent straight to `plan-area`) | `eval/chain_probe.py` on `eval/chain_cases.json` (7 cases, model calls) | a case whose `forbid` skill was invoked fails; run on purpose, not in CI |
| `implement-plan` finished and nobody ships the integration branch | nothing mechanical | **NOT CAUGHT** — the router's row after `implement-plan`; the plan stays `in-progress` and `status` shows it |
| production code edited before a RED | `tdd-dev` (`red_check.py`) | owned there |
| a decision written by hand | `architecture`'s hook | owned there |

## What would make this skill promotable

1. `chain_probe.py` run on the 7 cases with this version, before/after pasted here.
2. The two **NOT CAUGHT** rows get a check or stay declared by name.
