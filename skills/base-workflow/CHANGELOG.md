# Changelog — base-workflow

## 1.1.1 — 2026-12-21

- The body is back to 60 lines (validate_suite form gate): the intro loses two clauses its table already shows.

## 1.1.0 — 2026-12-21

- Owner-approved: code against a library, framework, API or external service routes to `source-driven-development`, citing the official docs.

## 1.0.1 — 2026-12-21

- SNELLIRE-2: deleted the waits for an approval.

## 1.0.0 — 2026-12-21

- **Why:** build-loop plan phase 6 (polaris-os#799): `base-workflow` becomes a router only, like Pocock's `ask-matt`: it names which step comes next, nothing more. It restated rules owned elsewhere (size → `grill`, RED and suite cadence → `tdd-dev`, diff audit → `review`, ambition questions → `critic`, story/debt → `story`/`issue-contract`, merge consent → `shipol`, plan close → `plan-area`, decisions → `architecture`) and contradicted them (C3, C6, C7, C10, C11, C13 in `docs/modules/build-loop/audits/2026-12-20-inventory-rules.md`).
- **Change:** SKILL names the case and its skill, then the next step of the cycle `grill` → `story` → `plan-area` → `implement-plan` → `shipol` (helpers `grill`, `tdd-dev`, `review`; `bugfix` for bugs); after `implement-plan`'s `<promise>COMPLETE</promise>` it hands the integration branch `build/<plan-name>` to `shipol`; after the merge it names `plan-area` close. References: `go-deeper.md` moved to `critic` (its owner; the prior-art rider now links `architecture`'s design verb); `chains.md` merged into the SKILL tables; `method.md`, `execution.md`, `examples.md` dropped; `subagents.md` kept (parallel slices are `implement-plan`'s); `bypass-test.md` rewritten for the router. `eval/checks.json` c1–c4 assert the router, not the method.
- **Dropped, no owner left (written here as the plan asks):** the default thresholds when a repo declares none (≤ 20 lines per function, ≤ 3 parameters, ≤ 2 nesting levels, ≤ 200 lines and ≤ 10 functions per file, coverage ≥ 80%) — `review`'s `constraints` axis reads only declared rules; the phase-calibration rule (design phase: root rewrite by default) — `bugfix`'s option A/B with the top fix by default covers bugs, nothing covers features; the quality-gate list (pre-commit lint/types/tests, `.env` ignored, no secrets in `VITE_*`/`NEXT_PUBLIC_*`, Zod/Pydantic at boundaries) — `shipol` runs the repo's `verify` and `review`'s `security` axis scans secrets and injection; the stack command table and the TODO/bug templates (superseded by slice beads and the repo's `ship.verify`); the worked examples; the rationalizations and red-flags tables; the SCC cycle measure as a build step (still `architecture`'s audit arm, no longer asked for on every change). None was enforced by a check.
- **Measured:** SKILL body 709 → 498 words (61 → 60 lines); references 4,804 → 522 words (7 → 2 files). Allowlist lines removed by this phase: 20 (all 15 «build-loop plan phase 6» lines, cycle lines left 0, plus 5 outside-cycle lines that went stale: `bugfix`×2, `critic`×3). `plan-area` + `implement-plan` + `base-workflow` = 1,608 SKILL + 3,354 reference words (Done when: ≤ 3,000 / ≤ 4,500). Routing not re-run with `chain_probe.py` (model calls).

## 0.13.1 — 2026-12-20

- **Why:** same owner request; 0.13.0 told bugfix that higher rungs are never extra scope, and pushed SKILL.md to 62 lines.
- **Change:** `go-deeper.md`: in bugfix the fresh agent picks the rung and the fix implements it; the stop rule no longer sends a bug out of bugfix; the rider says the change is as large as the picked rung needs. Step 2 back to two lines: "aim higher" → `/be-ambitious` (robonuggets, installed unmodified).
- **Measured:** wording only; covered by the bugfix eval run that follows. Version bump: patch.

## 0.13.0 — 2026-12-20

- **Why:** owner 2026-12-20 («sisi devi integrarla al top») on robonuggets/be-ambitious (MIT), the skill version of the Rieseberg article whose Depth prompt go-deeper already carries.
- **Change:** `references/go-deeper.md` adds the article's rules (better not bigger, the expert's instruments, an outside judge, the hard target as reasonable, ambition raises the standard not the permissions), Altitude (three-rung ladder, highest rung with a judge, no judge → one rung down) and Range (task as verbs, a crew of fields each doing its real job). Step 2 records the picked rung; "aim higher" / "sii più ambizioso" routes to it.
- **Measured:** mode B, six-case eval (docs/modules/polaris-harness/audits/2026-12-19-architect-prior-art-eval/runs/bugfix-1.10.1/README.md). Bugfix alone, no go-deeper: 0/3 bad cases caught, 0/3 controls refused. Agent made to read go-deeper first: old text 2/2 caught (c1, c3), new text 1/2, controls 0/1 refused in both. n is small; the new text showed no lift on bugs (preregistered bar not met), so its claim is limited to non-bug work, not yet measured there. Version bump: minor.

## 0.12.0 — 2026-12-19

- Step 1: a new customer need → `story`, which writes a proposal, never an issue. A story In ciclo → the lane opens its scopes as sub-issues as it finds them (3–5, `~` nice-to-haves, no owner approval; `story/references/board.md` §6): a small scope → `tdd-dev` with no plan file, else its plan.

## 0.11.2 — 2026-12-19

- `references/go-deeper.md`: source cited (Felix Rieseberg, "How to be more ambitious: a tutorial for humans with models", 2026-10-13; Depth only); a rider on question 3 marked as an agent addition (look for an existing solution and cite it, or say none fits and why); the stop rule says what happens below it (bugfix's judge-the-cause → `architecture design`). The owner's prompt is unchanged. Version bump: patch.

## 0.11.1 — 2026-12-19

- Step 1: a Bug/Debito issue needs no story and is never linked to one.

## 0.11.0 — 2026-12-19

- Step 1: a Bug/Debito issue counts as the story (no STOP); a story found wrong → `/story cambia #N` (agents and panels only propose it as a comment, never edit the body); debt left → `issue-contract --kind debt`, never a TODO. Old steps 4 and 5 merged to stay within 60 lines.

## 0.10.0 — 2026-12-18

- **Story first** (step 1, before routing): «which story and scope is this?». A new customer need → `story`; a reproduced bug → `bugfix`; work on an existing scope → its plan; anything else with no story → STOP and ask the person, opening no plan and no lane. The changes in «Not for» (typo, doc line, config value) stay exempt. Observed: agents opened plans and lanes with no story, and 25 open plans drifted from the board.
- To stay within 60 body lines, «At a STOP, ask» merged into the next-step line and «When» became one line.

## 0.9.0 — 2026-12-17

- **Go deeper before work starts** (step 1, `references/go-deeper.md`): before `grill`, `bugfix`, `plan-area`, `tdd-dev` or `prompt-engineering`, answer the owner's prompt verbatim (a top professional, the rawest material, methods and tools, an oracle other than you or me), with evidence, where the work is tracked. The owner's three #3530 rework rules ride with it: question 2 includes every writer and reader of the touched field; an existing implementation is reused or unified, never copied; a parity or duplication finding is never closed as pre-existing. A three-line stop rule sends a class (more than two siblings, or a fix that judges meaning by matching words) to Full Lane. Owner 2026-12-16/17.
- Eval, not cold reads, proves it: blind critic runs on #3530 and #3529 caught 0/2 with main's skills and 2/2 with this text; merged controls refused 2/3 in both arms ([[docs/modules/polaris-harness/audits/2026-12-17-go-deeper-eval/README]]). A draft grown to 71 lines by seven cold-read rounds was cut back on the PM's decision.
- To fit the 60-line body, «What it does», «When» and «Output» were tightened; the `chain_probe.py` pointer moved to `references/chains.md`.

## 0.8.1 — 2026-12-16

- `references/subagents.md` names the agent per step, in order: explore (`eval-explorer`) → implement (`lane-implementer-backend` / `-frontend`) → suite (`lane-suite`) → review ∥ breaker (`lane-reviewer` ∥ `lane-breaker`) → walk (`lane-real-tester`); a `lane-*` agent pins its model, so the dispatch names the agent, not a `model`.

## 0.8.0 — 2026-12-16

- **Subagents** (step 6, rules in `references/subagents.md`, so the body stays within 60 lines): when to spawn (fresh context a skill asks for, or a read far larger than its answer), which agent (the repository's, model pinned in its file), at most 3 at once, a ≤ 15-line brief with a `NONCE`, and the `.lane/<sha>/<agent>-<n>.json` trace with the real `agent-<id>`. Owner 2026-12-14/16: one panel per lane, its checks are its own subagents. Proposal: `docs/modules/polaris-harness/audits/2026-12-16-subagent-catalogue.md`.

## 0.7.4 — 2026-11-25

- Points at `shipol` (was `ship`): the Polaris door was renamed to stop colliding with the host's /ship. Behaviour unchanged.

## 0.7.3 — 2026-10-27

- Router row for decisions: `doc` writes the area README, or ARCHITECTURE.md when no area is named. Founder 2026-10-27: each area has one document besides its plans, its README.

## 0.7.2 — 2026-10-26

- An eval case no longer names a private project (promotion leak gate).

## 0.7.1 — 2026-10-26

- Chain probe: the open-idea case expects `grill` first and `architecture` named as the next step
  (measured 2026-10-26: grill found the ADR that forbids an interface with one implementation and
  asked who the second consumer is — the decision does not exist yet). A new case, a decision
  already taken, must go straight to `architecture` (PASS 1/1).

## 0.7.0 — 2026-10-25

- SKILL.md is now the router and nothing else (founder: "the only thing it should have is which
  skill to call, how and why"): step 1 is the case → skill → why table, step 2 the hand-off table
  (after → next, or STOP with the options), step 3 asks at a STOP. The method (understand, design,
  test first, verify) moved out of the body into `references/method.md` and the skills that apply it.
- `eval/chain_probe.py` also checks the hand-off: a case's `next_any` must appear in the agent's
  last message. Eval prompts and the changelog no longer name a product.
- Every decision goes through `/architecture decide` (founder: one standard, from any skill and
  phase; `design` first when options are open, `doc` for ARCHITECTURE.md); architecture before the
  plan. A PreToolUse hook on the founder's machine refuses hand-written ADR/DEC/decisions.md/
  ARCHITECTURE.md. New probe case `architecture-before-plan`; a STOP that asks counts as a hand-off.
- Version bump: minor, from 0.6.1.

## 0.6.1 — 2026-10-25

- Follows the rename `implement` → `implement-plan` (references, `invoked-by`, eval tuples). Text only.
- Version bump: patch, from 0.6.0.

## 0.6.0 — 2026-10-25

- New `references/chains.md`: the map of hand-offs (diagram + table: situation → chain → why → when to stop and ask). Step 8: after each skill, propose its `Next:` against the map; at a STOP, ask with the options. Founder: the structured logic must not depend on the person remembering the chain.
- `eval/chain_probe.py` + `eval/chain_cases.json`: runs Claude Code headless on 5 real cases (idea, bug, scoped Medium, done, track-only) and reads which skills it actually invoked. Baseline 2026-10-25, Sonnet, before this change: 0/5 in an empty repo and 0/5 in a read-only product-repo worktree — the agent acts directly (e.g. `bd create`) instead of invoking the skill. The entry, not the chain, is the gap.
- Version bump: minor, from 0.5.2.

## 0.5.2 — 2026-10-25

- Medium and Large route through `plan-area` (renamed from `plan`). No behaviour change.
- Version bump: patch, from 0.5.1.

## 0.5.1 — 2026-10-25

- `status: active`. It carried the ◇ marker, which the standard reserves for active skills, and it
  is on the approved public list of 26 skills.

## 0.5.0 — 2026-10-24

- The 60-line form (56-line body): the method now sizes the work by operating model §2 and takes
  that size's path through the phases of §3, pointing at the model instead of restating it. The
  previous body (grading, the arc, thresholds, the simplicity ladder, architecture while coding,
  phase calibration, quality gates, rationalizations) moved to `references/method.md`.
- `## Where this goes` now says `This skill produces: **none**`: the design of Medium and Large
  work belongs to the plan file (`plan`), not to a spec this skill writes.
- Prior-art search also asks the agent memory (`ai-memory-retrieval`, skipped if absent).
- Description starts "◇ Polaris — ". First `eval/`: 11 trigger cases (7 should, 4 should-not),
  4 behavioural checks, train/test split.
- Version bump: minor, from 0.4.0. Spec: `docs/modules/polaris-harness/specs/2026-10-24-operating-model.md` (DEC-polaris-operating-model-001).


## 0.4.0 — 2026-10-24

- Baseline: the version this skill carried when the per-skill CHANGELOG became a gate (`_standard/check_skill_changelog.py`). Earlier history is in git.
