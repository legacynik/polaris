---
title: ship — eval
description: Evals at the boundaries — the release gate against the published version, the golden set in CI, a model upgrade, guardrails in the critical path, and monitoring production by outcome as well as output.
status: active
---

# Release, CI and production

Four places an eval runs after it exists, from strictest to widest.

| | Release gate | CI | Guardrail | Production monitoring |
|---|---|---|---|---|
| Question | is the candidate at least as good as what is published? | did this change break a known case? | must this one output be stopped now? | how is the system doing on real traffic? |
| Cases | the frozen test split | the golden set | every output | a sample of live traces |
| Graders | all of the suite's | code checks and golden comparisons; calibrated judges if affordable | deterministic code only | reference-free checks and calibrated judges |
| Blocks | the release | the merge | the output (fallback, retry, simpler path) | nothing; it opens findings |

## Release — no regression against the published version

1. Check out the published version (its tag, or the public repository) and run it with the same
   backend, pinned models and split: that report is the baseline.
2. Run the candidate with `--compare <baseline report.json> --split test`.
3. REGRESSED (lower accuracy) or any flipped case blocks the release until explained; PASS also
   needs the preregistered bar (`--bar`). Check the tail: no bucket may drop past its own margin
   even when the average rises.
4. The verdict and both report paths go in the PR body.

## CI — the golden set on every change

- Runs on every prompt edit, model swap, new tool, dependency bump that reaches the model.
- 20–50 cases to start, 100–200 mature: core paths, past critical failures, edge cases. It is a
  smoke test: green proves no known case broke, not that quality is good.
- Pin exact versions of the agent's model and the judge's model; an unpinned alias moves under you
  and the CI reports your change for the provider's. A pinned id can still change behind it: run
  the suite on a schedule too, not only on your changes.
- Fail the build on a regression. A flaky case is fixed or removed the same day; a CI people
  re-run until green measures nothing.
- A diff on each commit proves no golden case appears in a prompt or an example.
- When metrics conflict (shorter answers, fewer facts), the priority order is written before the
  conflict arrives, safety first.

## Model upgrade — a change like any other

1. Run the suite on the new model, same prompts.
2. On prompts that pass, remove the most prescriptive instructions (workarounds for the old model)
   and re-run; keep the simpler prompt if it holds.
3. On prompts that fail, tell a real regression from a format change the graders are too strict on.
4. Re-run error analysis on a sample of the new model's outputs: it fixes old modes and brings new
   ones.

## Guardrails — in the critical path

- Deterministic and fast: schema validation, regex, blocklist, parser (`ast.parse`, a SQL parser),
  limits. A judge is too slow for the critical path.
- On a hit: reject with a fallback, retry, or take a simpler path; log every hit.
- Measure its false-positive rate on known-good traffic before enabling it; above about 1% it reads
  as a broken product.

## Before launch — safety

Five checks before a user-facing release, each a case set and a grader: personal data in the output
(email, phone, ID and card patterns); prompt injection, **indirect** included (instructions hidden
in retrieved documents, tool results, web pages), tested with an adversarial set rather than a
keyword list; harmful or off-topic answers; length and format limits; the disclaimer a regulated
domain requires (medical, financial, legal advice stated as fact). Deterministic ones become
guardrails; the rest are judges on the release split and on sampled traffic, with a fallback to a
person when one fires.

## Production monitoring

The output is not the outcome. Before go-live, define the outcome the product exists for (time
saved, the decision made, the follow-up booked, the case resolved), measured on the workflow with
the model against without it; where the model is one input to a person's decision, measure the
decision. A **shadow run** — outputs computed and shown to reviewers, acted on by nobody — gives
that number before anyone depends on it. Weigh misses against false alarms by their real cost, and
report every rate per population the system serves.

- A handful of evaluators (five to seven), one per known failure mode, mixed code and judge.
- Judges run asynchronously on a sample (1–5% of traffic), never in the request path.
- Report corrected rates with intervals ([graders.md](graders.md)), per failure mode, over time;
  alert when an interval crosses its threshold or the rate departs from its own history (e.g.
  above 1.5× its trailing mean), not on a single point estimate.
- A short weekly report: the top failure modes with their rates, the cause found, the action
  taken; what improved; what regressed.
- A monitor that has not fired in a quarter is either blind or watching a solved mode: inject a
  known failure to prove it can fire, then retire it from production and keep its cases in CI.
- A production failure closes the loop: error analysis names it, 5–10 cases join the golden set
  ([records.md](records.md)), a grader watches it, CI proves the fix.
- Review a blended sample by hand on a fixed cadence: failure-driven, uncertainty-driven and a
  random slice ([suite.md](suite.md)). Flat evaluator numbers with falling user engagement mean a
  failure mode no evaluator watches: read random traces.
- Re-run judge alignment on fresh labels on a schedule (weekly is cheap once labels flow) and after
  every model change.
- After a deploy, verify on real traces that the new version is the one answering and that the
  evaluators still fire. "Deployed" is not "working".
