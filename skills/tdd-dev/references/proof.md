---
title: tdd-dev — what record and prove accept
description: Runner outcomes, the break runner, frontend runners, existing fixes, the log and its verifiers, and the frozen-test grader. Read when a command refuses or a case is unusual.
status: active
---

# What `record` and `prove` accept

## Runner outcomes

`record` writes RED or GREEN, or exits **2 with a cause and no row**: missing cwd, syntax error,
zero tests, collection or import error, signal death. Those prove the harness broke, not the
behaviour missing (fourteen staged REDs once had to be removed by hand). `red_signatures.py`
decides from anchored, runner-specific lines captured from real output; a new runner needs a new
signature and capture, never a wider pattern (bare `FAILED` also comes from make, buildkit, git).

Never put a secret in `--cmd`: the log stores it and is committed. Pass DSNs and keys through the
environment the harness reads.

## The break

`prove` (or `break` alone) copies the working tree, links the ignored `venv`, `.venv` and
`node_modules`, runs the command unbroken (it must pass there), replaces one exact text present
once in one production file, and runs it again. The real tree is never written; if it changes
during the run (a runner that syncs, like `uv run`), the result is inconclusive. Pytest counts a
red only when the named test fails on a check raised in test code: a crash, an assert in
production code, a skip or another test's failure is inconclusive. Run unittest files through
pytest. Test code is never the break target.

Frontend: `--runner vitest|playwright --report <rel>.json` with `--test FILE::exact name`. The red
counts only when the runner's JSON report names exactly that one test failing on an assertion
whose stack holds the test file.

## Existing fix, stochastic behaviour

A fix already in the tree recovers its RED through `break` (the fix reverted in place, then
restored), never a stash or a deletion. Stochastic behaviour: wrap N
runs and the declared threshold in one deterministic PASS/FAIL command.

## The log and its readers

One JSONL per task. Rows: RED and GREEN (`rosso`, `file_sha`), break (`break: {file, old, new}`),
optional suite (`suite: true`). `verify --log --test` requires a RED, then a later GREEN, on the
same test-file hash; `--break` also a red break after that GREEN; `--suite-cmd` a matching green
suite after it. `bugfix` and `implement-plan` run `verify` on this log; `prove`
writes the same rows. `suite` stays for callers that still want the suite in the receipt.

## Measuring test value

`scripts/test_value_grade.py <feature-dir> <candidate-test.py>` runs a frozen test against base,
solution, a private refactor and at least two mutants. VALUABLE: behavioural failure on base, pass
on solution and refactor, every mutant killed, bytes unchanged. It calibrates, it does not judge
seams: admission stays a contract judgement.
