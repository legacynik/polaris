---
name: bugfix
description: ◇ Polaris — Fix a bug at its root in six steps — reproduce, localize, reduce, diagnose, guard with a test seen red, verify end to end — with the «Diagnosi» comment on the issue before any code. Use when a traceback, a bug issue, a red test or build, a test that lied (green with the bug still there), a log error or "this doesn't work" arrives. Requires gh, tdd-dev and issue-contract. Not for an urgent production incident, which needs a hotfix, nor a third-party bug untestable here.
version: 2.0.3
user-invocable: true
auto: true
status: active
job: take a bug from symptom to a root-cause fix guarded by a test that was seen red
when_not: urgent production incident (hotfix first) · sub-5-line single-file change with no behaviour change · a third-party bug you cannot test here (workaround plus upstream issue) · "doesn't work" with no symptom yet
lifecycle: the plan lives in the issue's «Diagnosi» comment, the proof in tdd-dev's log and the PR; side findings go through issue-contract
invokes: [tdd-dev, real-testing, architecture]
invoked-by: [human, issue-contract, cron-sweep]
io: a bug (issue, traceback, log, red test) → «Diagnosi» on the issue, the fix with its regression test, the PR
---

# bugfix

## What it does

Stop the line, keep the evidence, fix the cause, not the symptom. Six steps after Addy Osmani's
`debugging-and-error-recovery`, plus the three things our own failures taught: count the real
cases before guessing, find the one place that owns the decision behind the bug, and write the
plan on the issue before code. The PR gate refuses a PR on a `bug` issue without its «Diagnosi».

## When

- A traceback, a bug issue, a red test or build, a log error, "it worked yesterday".

## Steps

1. **Reproduce.** Make it fail on demand: one command that exits non-zero, from the real data. Count
   the symptom's population first (every trace or row in the window, by outcome and by candidate
   cause): a cause that explains a minority is not the cause. Check what actually runs (deployed
   SHA, flags, loaded data). Cannot reproduce → the tree in `references/triage.md`.
2. **Localize.** Which layer fails (`references/triage.md`); a regression → `git bisect run` with
   the failing command. Search the tracker once for twins of the symptom.
3. **Reduce.** Strip input and code to the smallest case that still fails.
4. **Diagnose, then post the «Diagnosi».** Ask why until the cause is a `path:line` the command proves.
   Find the **owner** (the one place the decision behind the bug is written: rule, threshold,
   mapping) and every **copy** of it. One issue comment opening with «Diagnosi»: cause, owner,
   copies, A (the patch) and B (through the owner, copies deleted), each with its test. The owner
   of the repo picks; absent → B when there is more than one copy or the cause bypasses the
   owner, else A. A fix that adds a condition nobody asked for lists it for the owner. A cause in
   a boundary, interface or schema → `architecture design` first.
5. **Guard.** Through `tdd-dev`: the regression test through the public seam, RED recorded, the
   minimum fix, GREEN, a break that turns it red, the suite green.
6. **Verify end to end.** The suite and the build; a runtime behaviour → `real-testing` on the real
   path. Then `shipol`; the PR names `Fixes #N`.

**Stop rule.** Three fixes that did not hold → write in the issue what was tried and what
each showed. A defect found on the way that is not this bug → `issue-contract`,
never fixed here.

## Output

The «Diagnosi» comment, the fix with its regression test and tdd-dev's proof, the PR.
**Next:** `shipol`; stopped by the stop rule → the owner.

## Not for

- An urgent production incident: hotfix first, this skill after.
- Feature work disguised as a bug: `plan-area`.
