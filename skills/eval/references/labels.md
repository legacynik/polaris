---
title: labels — eval
description: Labels from people — one expert or a team, labelling independently, agreement per criterion, repairing the rubric instead of the labels, criteria drift, and the review surface and queue that keep people reading traces.
status: active
---

# Labels from people

Every grader is trusted against labels, and labels are people's judgment: different across people,
inconsistent within one person over time. Done when the labels are reproducible by someone holding
only the rubric.

## One expert or a team

**One principal expert** whose call is the truth is simpler and faster. It holds when one trusted
person owns what "good" means, the criteria sit inside their expertise, and the volume fits their
time; reviewing traces surfaces preferences they could not state up front. A developer standing in
for the expert, or a convenient manager, is a proxy: check their calls against real user feedback.

Go to a **team** when the domain is too wide for one person, stakeholders contest the criteria, or
the process must be shown to be rigorous. When people legitimately disagree on what is correct
(offence, taste, values), who labels decides the truth: draw labellers from the groups the output
affects, and report results per group.

## The team procedure

1. A draft rubric per criterion: a working definition and a few PASS/FAIL examples, usually the
   failure modes from error analysis ([suite.md](suite.md)).
2. A shared set of 20–50 traces, **deliberately including borderline ones**: agreement on easy cases
   proves nothing.
3. **Label independently, no discussion.** The point is to surface different readings; talking first
   measures consensus, and the next labeller, holding only the rubric, reads it their own way.
4. **Agreement per criterion**, never one number across criteria. Raw agreement flatters, and more
   so as the system improves (at 90% PASS, chance agreement is 82%):

   | Situation | Statistic | Bar |
   |---|---|---|
   | two labellers, every item | Cohen's kappa | ≥ 0.6 |
   | three or more labellers | Fleiss' kappa | ≥ 0.6 |
   | ordinal labels where distance matters | weighted kappa | ≥ 0.6 |
   | missing labels, uneven coverage, any scale | Krippendorff's alpha | ≥ 0.8 (0.67–0.8 tentative) |

   Below the bar, stop labelling: more labels are more inconsistent data.
5. **Alignment, one criterion at a time**, with a moderator who did not label. Per disagreement, about
   five minutes: what did each person read? which word or gap in the rubric allowed both readings?
   what change would make the next labeller agree? Unresolved → flag it and move on.
6. **Repair the rubric, never the label**: clarify a word; add the disputed case as an example;
   add an if/then decision rule; **split the criterion** (stuck around 0.3–0.4 is two criteria
   under one name); or declare the irreducible ambiguity with a tiebreaker. Still split after
   discussion → a binding call by the owner, written into the rubric. A majority vote settles a
   label and teaches nothing; use it only to finalise labels once the rubric is stable.
7. Write the guideline as decisions on edge cases ("if you see X, label it Y, because…") and keep a
   regular calibration session on fresh traces, not only at the start.
8. Repeat until every criterion that matters clears the bar; then one person may label the rest
   with the rubric. Keep the rubric, its change log and the labels: they are the judge's truth.

Label several criteria in one pass over a trace; measure and align them one by one. PASS/FAIL beats
an ordinal scale until the product is mature enough to rank among acceptable outputs.

## Criteria drift

What counts as good moves as people see more data: they revise earlier labels and invent new
categories. That is expected. Labels stay revisable, a revision is a new dataset version
([records.md](records.md)), and a judge calibrated on the old standard is recalibrated
([graders.md](graders.md)).

## The review surface

Whether people keep reading traces decides whether new failure modes keep surfacing. A trace in a
spreadsheet row costs minutes of reconstruction; laid out to read, seconds.

- Start in the trace platform you already have; for a week, write down every friction (a missing
  filter, an unreadable blob). That list is what to build; a small custom review page is cheap to make.
- **Hotkeys first** (next, PASS, FAIL, defer): the largest speed gain for the least work.
- PASS / FAIL / **defer** up front; the failure tags appear only after FAIL, and FAIL asks for a
  rationale. Defer keeps a guess out of the dataset.
- The trace reads as the user met it: every tool call and retrieval in its own collapsible panel,
  the output rendered as the real thing (an email as an email), the entities that carry errors
  (prices, places, dates) highlighted; version, segment and evaluator results beside it.
- Tags from the failure modes, a free-text note for open coding, comments marked on the exact span.
- Labels editable later; new tags addable mid-stream. Bulk tagging of a cluster only after reading it.
- Filters on what matters to the product (channel, segment, version) and progress per bucket.

## The queue

- **Push, do not wait**: a scheduled job picks a batch (the sampling blend in [suite.md](suite.md))
  and sends it to reviewers; safety hits and broken tool calls page someone at once.
- One action from a reviewed trace into the golden set; one into a bug or a bead.
- Where reviewers and a judge disagree is the next calibration set ([graders.md](graders.md)).
