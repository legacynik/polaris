---
title: graders — eval
description: Choose the grader for each failure mode (code check, golden comparison, reference-free check, LLM judge, person), score several candidates per input, build a judge, calibrate it with TPR/TNR (and unstick a stalled one), correct its rate with an interval, watch its drift.
status: active
---

# Graders

A **grader** is whatever turns one output into PASS or FAIL for one failure mode. A **judge** is
the one kind of grader that is itself a model. Every judge is a grader; most graders should not be
judges.

## Choosing the grader — first row that fits wins

| The failure mode is… | Grader | Cost and trust |
|---|---|---|
| decidable by a rule: parses, matches a schema or regex, counts, executes, stays under a limit | **code check** | ms, $0, deterministic; trust it once it has been seen failing |
| a single right answer exists | **golden comparison**: exact match, normalised match, structural match (AST, JSON fields), numeric tolerance | cheap; needs labelled cases; penalises valid alternatives, so normalise first |
| a property of the output, no reference needed | **reference-free check** (code where possible: required fields present, forbidden terms absent, citations resolve) | cheap; runs on unlabeled production traffic |
| needs interpretation: faithfulness, tone, helpfulness, did it follow the instruction | **binary LLM judge**, one per mode, calibrated below | seconds and money per case; trusted only through TPR/TNR |
| contested, high-stakes or still being defined | **a person**, with a written rubric | slowest; the source of labels for everything above |

A score scale (1–5) without a rubric and an example per point drifts and disagrees. A judge that
grades three things grades none: split it into three binary judges.

**Several candidates per input** (five completions, a ranked list of calls): **Pass@k** — at least
one of the top k passes; **Precision@k** — the share of the top k that pass; **Recall@k** — the share
of all right answers found in the top k. For repetition, average pairwise similarity over the pairs
that matter (today's output against the last week's), not over every pair: the choice of pairs
decides what the number sees.

## Building a judge

The prompt has four parts:
1. **One narrow criterion**, worded from the failure-mode notes.
2. **PASS and FAIL definitions**, precise, with the boundary spelled out, plus what does **not**
   count as a failure (the near-misses a strict reader would wrongly fail).
3. **Examples from `train` only**, each with its reasoning: at least one clear PASS, one clear FAIL
   and one borderline case. Leaving examples out is the most common reason a judge underperforms;
   one to eight are enough.
4. **Structured output**: `{"reasoning": "...", "answer": "PASS" | "FAIL"}`, reasoning first, one
   or two sentences.

On a long input the judge sees only the relevant portion (the paragraph a summary sentence came
from), or judges chunk by chunk and the verdicts are aggregated.

The words come from `prompt-engineering` (`references/write-judge.md` there). Pin the judge model's
exact version, prefer a family other than the one under test, temperature 0. A model that takes no
temperature (a reasoning model) is pinned by id **and** effort, both logged on every run; take the
lowest effort that holds TPR and TNR, recalibrate when either changes, and when its verdicts vary
across runs score the majority of three. Revalidate on the replacement before a pinned model is
retired.

## Calibrating it

1. **Labels.** Hand-label 100–200 cases from real traces, both PASS and FAIL, by people who know
   the product ([labels.md](labels.md): one expert or several, agreement, the review surface).
   Agreement statistics compare peers; once labels are the truth, the judge is a classifier and
   gets TPR and TNR, never kappa.
2. **Splits.** train 10–20% · dev 40–45% · test 40–45%, 30–50 of each label in dev and test.
   Production may be 95% PASS; the split is balanced on purpose.
3. **Iterate on dev.** Run the whole dev set; compute **TPR** (true PASS judged PASS) and **TNR**
   (true FAIL judged FAIL); read every false PASS and false FAIL; sharpen the wording, swap the
   examples, move a missing edge case into train, or fix a label you now disagree with. Read the
   miss to pick the cure: low TNR (failures passed) → explicit fail criteria and more FAIL examples;
   low TPR (good outputs failed) → a sharper "not a failure" list and PASS examples on the boundary;
   both low → the criterion itself is wrong, rewrite it. Repeat until
   both exceed 0.9, or the bar the cost of a miss sets (missing a failure that costs money → push
   TNR). Iterate by hand before any automated prompt optimiser: you learn the boundary, and only a
   person may change a label.
   **Stalled below the bar**: a stronger judge model; the criterion split into narrower checks, one
   judge each; better labels (more borderline cases, labelled by someone who knows the product).
4. **Measure test once**, after freezing the prompt. Suspiciously high numbers mean leakage: a test
   case is in the prompt.

Precision and recall hide which way the judge errs; agreement rises with the pass rate and
flatters the judge. TPR and TNR are the two ways a judge misestimates a pass rate.

## Using its numbers

On unlabeled traces the judge's raw pass rate is biased. Correct it:

```
true_rate ≈ (observed_pass_rate + TNR − 1) / (TPR + TNR − 1)      clipped to [0, 1]
```

Meaningless when TPR + TNR ≈ 1 (the judge is guessing). Give an interval: bootstrap the test set,
recompute TPR, TNR and the corrected rate each time, report the 2.5th–97.5th percentiles. Raising
TPR narrows the interval most.

Judge errors mostly widen the interval rather than shift the estimate, so the interval is the
decision: a low upper bound on the failure rate is acceptable; a wide interval means improve the
judge before touching the target.

## Biases and drift

- **Position**: shuffle candidate order in pairwise comparisons; run both orders when it matters.
- **Verbosity**: longer answers win unearned; include a short correct answer among the examples.
- **Self-preference**: a judge rates its own family higher; judge with another family.
- **Leniency**: unsure judges pass; state that doubt is FAIL and show FAIL examples.
- **Deference**: a confident, fluent answer that is wrong still passes; include such cases among the
  FAIL examples.
- **Anchoring**: the first piece of evidence decides; the prompt asks for all the evidence before the
  verdict, reasoning before answer.
- **Drift is silent**: provider models move behind unpinned aliases and the team's standard moves
  too. Re-run alignment on fresh labels every few weeks and on any model or criterion change.
  Never change a judge inside a campaign it is grading: freeze, finish, then recalibrate. A new
  failure mode seen in production adds examples to all three splits.
- **Cost**: code checks on everything, a cheap judge on what they pass, a stronger judge on a sample;
  identical input and output judged once (cache by their hash). Stacking judges only helps if their
  errors differ: measure, on the labelled set, how many cases both tiers get wrong; a shared miss
  passes every tier.
- **A judge that fails** (unparseable reply, timeout) is excluded and counted, never scored. A
  fabricated score on a judge error poisons the average silently.
