---
title: systems — eval
description: What changes when the target is an agent, a multi-turn conversation, a retrieval pipeline, a tool-using system, or works on long documents, extractions or images — the agency level, per-stage metrics, where the first failure hides and which metric to use.
status: active
---

# Agents, conversations, retrieval, tools

The method is the same; what changes is where the first failure hides. Measure each stage on its
own beside the end-to-end number (one metric per sub-agent: right intent, right tables, the query
ran, close to the reference): when the total drops, the stage metrics say which one regressed.

## Agency first

Before any error analysis, write down how much the system may do on its own: search, choose and send
without asking, or show results and ask before anything irreversible. Neither is wrong; the spec
decides what a failure is (a high-agency agent that keeps asking fails, a low-agency one that sends
without asking fails). The same goes for ambiguity: ask the user or infer and continue, stated in the
prompt. Without that line, every surprising behaviour is an argument, not a label.

**Write tools before read tools**: a wrong search is seen and redone; a sent email, an overwritten
price, a deleted row is not. Grade the writes harder and first.

## Multi-turn conversations

- **Session first.** One PASS/FAIL per conversation: was the user's goal met? Drill into turns only
  in sessions that failed; scoring every turn by default is expensive and noisy.
- **Is it really multi-turn?** Condense the failing turn into one prompt with all the context it
  needed. It still fails → a single-turn problem (grounding, retrieval, instruction). It passes →
  truncate the conversation just before the failing turn and sample it many times: the rate at
  which the constraint survives is the multi-turn number.
- **Coherence checks** only when memory is the suspect: a preference stated early and ignored later,
  a later turn contradicting an earlier one, a multi-step task losing track of what is done.
- **Numbers per session set**: goal reached (task completion), constraints kept across turns
  (retention), contradictions per conversation, turns to resolution. A synthetic multi-turn case is
  the list of turns plus the failure mode it probes.
- **Vary the length**: many conversations hold for three turns and break past ten; a suite of short
  ones never sees it. Turn the truncated prefixes above into a dataset and sample each many times.
- **Simulated users** (a model playing the user, one persona and goal per run) give thousands of
  conversations to measure a fix on before it meets real users; confirm the gain on production.
- **Perturbations** on passing conversations: change the goal halfway, add ambiguity to a clear
  message, contradict the agent; one change at a time. Models often commit early and do not revise.

## Retrieval

- Evaluate retrieval separately from generation: if the retriever misses the evidence, nothing on
  the generation side can fix the answer. Swap in unrelated context: an unchanged answer means the
  model ignores retrieval, and the fix is the prompt ("answer only from the documents; say when
  they do not contain it"), not the retriever.
- **Recall first** in the first stage: a model survives noise in the context, never missing
  evidence. Position matters on its own: evidence buried mid-context is used far less than at the
  start or end, so check where the answering chunk lands. Choose k by question type: a single fact
  needs 1–2, a synthesis 5–10.
- Diagnose a wrong answer in order: was the right document retrieved? does it contain the answer?
  only then the generation. Keyword retrieval with a default tokenizer drops numbers, units and
  fractions; a domain tokenizer that keeps them is part of the retriever under test.
- Metrics by stage: first-stage retrieval → **Recall@k**; reranking → **NDCG@k** (read beside
  recall: perfectly ordered mediocre documents score well); one key fact needed → **MRR**;
  multi-hop → Recall@k or NDCG@k; documents of graded usefulness (0–3) → NDCG@k.
- **Generation**, two independent checks: **faithfulness** (a judge given context and answer: every
  claim supported; fails as invented, omitted or distorted) and **relevance** (does it answer what
  was asked; a faithful answer about taxes to a question about fees fails).
- Synthetic questions: per chunk (the retriever's own units), a model extracts one fact and writes
  the question only it answers; the fact is the reference answer and the chunk the target, both
  known by construction. They copy the source's
  wording, flatter keyword search and skew to single-fact questions. Make hard ones: pick a chunk
  with a clear fact, find similar chunks without it, ask for a question only the first one answers
  using the others' vocabulary. Always add 20–30 real logged queries.
- Before blaming the embedding model, grid-search chunk size × overlap (plus splitting at headings,
  and headings prepended to each chunk), re-index each time and re-measure; overlap helps, bigger
  chunks are not automatically better.

## Tool calls — four stages, four fixes

| Stage | Fails as | Fix |
|---|---|---|
| selection | wrong tool, a tool that does not exist, a needed call missing | tool names and descriptions |
| arguments | schema-invalid, or valid but semantically wrong; injection in a value | schema validation, argument examples, sanitising |
| execution | runtime error, a silent empty result | handle and log errors; treat empty as a signal |
| output handling | result misread, a critical detail dropped, not integrated in the answer | a judge on consistency between tool output and answer |

## Agents with many steps

- Attribute each failing trace to its earliest failed step. For hundreds of traces, define discrete
  states and count transitions (last good state → first failed state); the hottest transitions say
  where to read first. Column totals mislead: a state may fail only when entered from one
  predecessor.
- The transition says where to start reading, not who is guilty: the cause may sit in the failing
  state itself. As fixes land the map should go sparse; a second map counting every transition,
  successes included, shows the paths the suite rarely exercises.
- A right answer reached through an unreliable path fails on the next slightly different input:
  grade the intermediate steps, not only the outcome.
- Every agent loop has a hard step cap and timeouts; a run that hit the cap, looped, or gave up
  early is its own failure mode.

## Documents, extractions, images

Separate input processing from reasoning, always: inspect what the model actually received (the
extracted text, the table as it was serialised, the OCR) before blaming the model for a bad input.
Evaluate the extraction step alone first.

- **Long documents**: accuracy drops as context grows even inside the window. Finding one fact →
  test whether it fails when the fact sits mid-document. Output that grows with the document
  (every name, every section) → chunk, process, aggregate; find the largest chunk that stays
  reliable (about 3–5 ideas the model must reason over).
- **Images**: check spatial relations, counts, text in the image and objects that are not there;
  the human reviewer looks at the image and a judge must itself read images.
