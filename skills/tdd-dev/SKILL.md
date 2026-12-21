---
name: tdd-dev
description: ◇ Polaris — Drive one behaviour change test-first, one vertical slice at a time — a hash-bound RED, the minimum code, then one `prove` call (GREEN plus a production break that must turn the test red). Refuses junk tests on names, paths, wording, config values or mirrors. Use for a feature or behaviour change, a reproducible bug's regression test, or a test accepted without an observed RED. Requires python ≥ 3.9 and pytest. Not for prototypes or configuration-only edits.
version: 3.0.1
user-invocable: true
status: active
job: drive one code change from an agreed public seam through a recorded RED and the minimum implementation to a proved GREEN whose test catches a real production break
when_not: load/performance thresholds · production observability probes · test-only cleanup · throwaway prototypes · generated code · configuration-only edits · third-party defects that cannot be reproduced in our code
io: consumes one acceptance criterion or reproducible defect, a test node id, its one-test command and a rosso_log path → produces the minimum code change and a hash-bound RED → GREEN → red-break log that `verify` accepts
lifecycle: the rosso_log is committed with the work item; the workflow that owns the change drains it when the item closes
invoked-by: [bugfix, implement-plan, human]
---

# tdd-dev

## A good test

- Behaviour through a public seam: an output, a side effect or an exit code a caller sees.
  The code inside can change entirely; the test does not.
- The expected value comes from an independent source: the contract, a worked example, a literal
  computed by hand. Never from the code under test, its helpers or its algorithm re-run.
- Doubles only at external or slow boundaries (network, payment, email, clock, randomness);
  owned code stays real, and the double earns no assertion.

## Junk, refused aloud

- **Implementation-coupled**: private helpers, mocks of owned code, call counts, internal order.
- **Tautological**: the expected value recomputed the way the code does; a fixture asserting itself.
- **Name, path, wording, config value**: a file exists, a doc holds a word, `MAX == 5`. Replace it
  with the behaviour: run the unit with inputs the test hands it, settings included.
- **Horizontal slicing**: all tests first, then all code. One test, then its code, then the next.

## What it does

Turns one acceptance criterion into one proved test: RED recorded on the unchanged test file,
the minimum production change, then `prove` shows GREEN and that a declared production break
turns the test red. **No production behaviour changes before its test has a recorded RED.**

## When

- A behaviour change or a reproducible bug (`bugfix` phase ②), one criterion at a time.
- A fix exists, or a green test was accepted, and nobody has seen its test fail.
- It runs inside the implementer subagent (`lane-implementer-*`, `implement-plan` dispatch);
  the main session receives only DONE and the log paths.

## Steps

1. **List the behaviours** (happy path, each error, each boundary); ≤ 3 tests per function.
   For the next one declare three lines: SEAM, BEHAVIOUR, ORACLE (`references/writing-tests.md`).
   A guard's test is the bypass, a recovery's test is the disaster.
2. **Write one test, record RED and read it.** It must fail because the behaviour is missing; a
   setup, import or environment failure is not RED (`record` exits 2 and writes nothing).
   `python3 scripts/red_check.py record --test <node> --cmd "<one-test-cmd>" --out <log>`
3. **Write the minimum code**, then prove it — GREEN, the break in a throwaway copy, verify:
   ```bash
   python3 scripts/red_check.py prove --test <node> --cmd "<one-test-cmd>" --log <log> \
     --file <prod-file> --old "<exact text>" --new "<broken text>"
   ```
   The break is a realistic bug (wrong branch, constant, missing effect). A green break means
   rewrite the test, never the break. Frontend, refusals, existing fixes: `references/proof.md`.
4. **Next slice.** Repeat 1–3. The regression suite runs once per slice or task (`lane-suite` or
   CI), never per test; a regression is fixed in production code, never by weakening a test.
   Refactoring belongs to review, not to this loop.

## Output

One line per test, `PROVE PASS <node> … -> <log>`, plus the commit. On FAIL: the step and cause
`prove` printed. Never deploys. **Next:** back to the caller (`implement-plan`, `bugfix`); alone, the router (`base-workflow`) names it.

## Not for

- Load or performance thresholds; production probes; test-only cleanup; generated code.
- Throwaway prototypes (`prototype`), configuration-only edits, third-party defects not ours.
