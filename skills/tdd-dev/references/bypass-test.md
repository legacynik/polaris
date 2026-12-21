---
title: tdd-dev — bypass tests
description: One case per defect, each with fails_before. A gate without its red bypass is a claim, not a gate.
status: active
---

# Bypass tests for `tdd-dev`

The case is written before the code and must succeed against the old version.

## B1 — `record` unusable from the CLI

`fails_before:` v0.1.0. `add_subparsers(dest="cmd")` and `--cmd` wrote the same attribute, so
`record` printed the help and wrote nothing; the selfcheck called `cmd_record()` directly and
never reached `main()`. Run 2026-08-17: before `EXIT=2`, no log; after `ROSSO exit=1 -> r.jsonl`.
Detection: `red_check.py --selfcheck` drives the CLI through a subprocess.

## B2 — GREEN claimed handoff without regression evidence

`fails_before:` v2.0.0. A RED/GREEN log plus a spoken "pytest passed". Fix: `suite` appends the
command and exit code; `verify --suite-cmd` refuses a missing, failing, mismatched or pre-GREEN
suite (`tests/fixtures/verify_casi.json`). Since 3.0.0 the suite runs per slice, not per test;
these branches still hold for callers that pass `--suite-cmd`.

## B3 — a test that catches nothing passes `prove`

`fails_before:` 3.0.0 draft, with the break step skipped. A mirror test
(`assert calc.price(3) == 3 * calc.RATE`) goes RED → GREEN cleanly and stays green when `RATE`
changes. Expected: `PROVE FAIL break: stays GREEN with calc.py broken: rewrite the test, never the
break`, exit 1. Detection: `tests/test_red_prove.py` (mutation run 2026-12-20: break step disabled →
that test fails; restored → 4 passed).
