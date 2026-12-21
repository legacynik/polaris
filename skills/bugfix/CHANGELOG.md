# Changelog — bugfix

## 2.0.3 — 2026-12-21

- Description only, no behaviour change: it names a test that lied (green with the bug still there) again, which 2.0 had dropped and the trigger eval missed, and excludes a third-party bug untestable here, as `when_not` already did.

## 2.0.2 — 2026-12-21

- Public-package hygiene, no behaviour change: product names replaced by generic words in the changelog and `references/triage.md`.

## 2.0.1 — 2026-12-21

- SNELLIRE-2: deleted the remaining waits for a person.

## 2.0.0 — 2026-12-21

- **Why:** owner 2026-12-21: «ha troppi passi consuma troppo bugfix... guarda quella di Osmani di
  debugging per spunto». 1.17 was 1,178 lines (SKILL, phases.md, fix_gate.py), 5.5× the words of
  Osmani's `debugging-and-error-recovery`, 12 gated stages and about four subagents per bug; on the
  product repo 0 of the 25 most recent closed bugs carried its «Diagnosi»: the stages were skipped.
- **Change:** six steps after Osmani (reproduce, localize, reduce, diagnose, guard, verify), keeping
  only the three pieces with a real failure behind them: count the real cases before a cause, owner
  and copies in the «Diagnosi» (18 reworked fixes of 2026-12-19), the real-path check. Removed:
  `fix_gate.py` and its 12 stages, `mutation.py` (tdd-dev's `break` proves the same), `lane_check.py`,
  `phases.md`, `bypass-test.md`, `contract-template.yml`, the be-ambitious subagent, the fix-loop
  score (now: three fixes that did not hold → stop), `firma`/`prod`/`deposito`, the Beads formula.
  Enforcement moved to the PR gate: `pr` 1.6.0 refuses a PR on a `bug` issue without «Diagnosi».
- **Measured:** SKILL.md 62 lines + `references/triage.md` 72, about 1,230 words, down from 9,320.
  Restore: `git show fc9fc620:skills-suite/bugfix/`.

## 1.17.0 — 2026-12-20

- **Why:** founder 2026-12-20 on the 1.14/1.15 rules: «non ha senso… basati su reale». The 18 reworked product fixes of 12-19 (cases c1–c18 in `audits/2026-12-19-architect-prior-art-eval/`) split on one fact: in every bad fix the product decision behind the bug was written in more than one place or its owner was bypassed (c1, c2, c3, c8, c9, c10, c11, c12); every good fix touched the one owner or reused it (c4–c6, c13–c15, c17, c18). c7 added a condition nobody asked for; c16 repeats a technical idiom, not a decision. The rule separates 17 of 18; `fratelli_rotti`, `seguito_b`, `principio`, `semplifica` separated none reliably (2×2 run: the hybrid picked A on c7 because of the proof rule).
- **Change:** stage `raggio` requires `padrone`, `copie`, `condizioni_aggiunte`; owner absent → B when the decision has more than one copy or `causa_in` is outside the owner's file, A otherwise; B above level 1 with one copy and the cause in the owner is refused. Removed `fratelli_rotti`, `seguito_b`, `principio`, `semplifica`.
- **Measured:** 4 tests in `tests/test_fix_gate_struttura.py`, RED on 1.16.0, GREEN, a break of each rule turns it red, bugfix suite green, red_check verify; selfcheck OK with a new FAIL case (decision in two places, owner absent, A). Behaviour eval: chapter case c10 from pre-fix code, next. Version bump: minor.

## 1.16.0 — 2026-12-20

- **Why:** 2×2 eval on the reworked 12-19 fixes (`audits/2026-12-19-architect-prior-art-eval/runs/2x2-1.7-vs-1.15/`): the fix plan reaches the cause with Opus + 1.15 (2/2 bad caught, 0/1 control widened), not with Sonnet + 1.15 (0/2), nor when Opus only writes the be-ambitious request and Sonnet plans (0/2). The depth comes from the model that writes the Diagnosi. Founder 2026-12-20: «Opus per coordinare e poi Sonnet esegue il piano, TDD».
- **Change:** step 2: step 1 (as-is, cause, Diagnosi with A/B) runs on the strongest model and coordinates; each step of the picked option goes to a standard-model implementer with the Diagnosi as its brief, through `tdd-dev`.
- **Measured:** plan depth as above (n = 3, one run per cell). Sonnet executing an Opus plan through TDD: not measured yet — next run. Version bump: minor.

## 1.15.0 — 2026-12-20

- **Why:** founder 2026-12-20: «ho paura che soluzione grande diventa overingeneering… la base è profonda anti debito tecnico e allineata ai principi di codice della repo». The product repo already writes its principles (backend/frontend AGENTS.md «Code»: no abstraction with one implementation, no code without callers; ARCHITECTURE.md invariants; ADR 0021 one source of truth per concept), prose only, checked by nobody.
- **Change:** stage `raggio`: B above level 1 needs `principio` (the repo rule it serves) and `semplifica: N -> M` with M < N (places doing the same thing, before and after); otherwise it is refused as overengineering.
- **Measured:** 2 new tests, RED on 1.14.0, GREEN, a break of each rule turns it red, bugfix suite green; selfcheck OK. Behaviour eval: next run, on new real cases. Version bump: minor.

## 1.14.0 — 2026-12-20

- **Why:** the 1.13.0 eval (owner absent → always B) caught 2/3 bad cases and still widened 3/3 controls: the fixers class every control structural, so B always ran. Owner 2026-12-20: «A con follow-up chiaro per B… se chiedi 2 soluzioni funziona meglio?». Measured split: on the bad cases A is the wrong fix, on the controls A is right; what tells them apart is proof that the same cause breaks other places today, or an existing solution.
- **Change:** owner absent → B only with `fratelli_rotti` or struttura `gia-risolto`; otherwise A plus `seguito_b` (one `issue-contract` issue stating B for the owner). A structural cause at level 1 passes only as A with the owner or with `seguito_b`.
- **Measured:** 2 new tests in `tests/test_fix_gate_struttura.py`, RED on 1.13.0, GREEN, a break of each rule turns it red, bugfix suite green, red_check verify rc=0; selfcheck OK. Behaviour eval: next run. Version bump: minor.

## 1.13.0 — 2026-12-20

- **Why:** owner 2026-12-20: the fix offers «una patch immediata oppure una risoluzione più approfondita, e si può decidere»; asked the default when he is away: «sempre soluzione top se non ci sono». The 1.12.0 eval caught 2/3 bad cases but widened all three controls: the rewriter picked rung 2 on every case, including local causes with nothing else broken.
- **Change:** the «Diagnosi» is the fix plan, with A (patch) and B (deeper level, or "nothing higher"), each with steps and test. Stage `raggio` requires `opzione_a`, `opzione_b`, `scelta`, `scelta_da`; A without the owner is refused; the owner may pick A even on a structural cause; a `locale` cause above level 1 needs `fratelli_rotti` (places showing the same defect today), so hygiene on healthy code stays a side finding.
- **Measured:** `tests/test_fix_gate_struttura.py` 4 new tests, each RED on the 1.12.0 gate (or before its rule), GREEN, a break of its rule turns it red, bugfix suite green, red_check verify rc=0; selfcheck OK with a new FAIL case (owner absent, A). Behaviour eval (`runs/bugfix-1.13.0/`, blind judge): caught 2/3, controls refused 3/3 — unchanged from 1.12.0; the fixers class the controls structural, so `fratelli_rotti` never fires. Version bump: minor.

## 1.12.0 — 2026-12-20

- **Why:** owner 2026-12-20 («higher fix va fatto comunque con bugfix, non voglio che ci rinunci»). The 1.11.0 rerun caught 1/3: in three of six runs the agent named the class-level fix, then declined it quoting «rungs 2–3 are design alternatives, never extra scope in this fix's PR» — a sentence that licensed the patch. The same agent also judged its own cause, and every other rule rewarded the minimum.
- **Change:** a fresh subagent (never the fixer) runs `/be-ambitious` on the bug and the as-is and rewrites it as a deeper request; the record carries `richiesta`, `livello` (1 this case, 2 the class at the cause, 3 it holds by itself), `livello_da`; the fix implements that level in this bugfix and the request is the DoD. `fix_gate.py` stage `raggio` refuses a missing field and a `strutturale`/`gia-risolto` cause at level 1. Removed: «never extra scope», «deeper, not bigger» on the patch, and the >2-siblings exit to Full Lane — the class is fixed here, several rosso→verde cycles if needed; only the owner's product or PUBLISHED-contract choice stops it. SKILL.md back under 60 lines.
- **Measured:** `tests/test_fix_gate_struttura.py` 2 new tests, RED recorded on the 1.11.0 gate, GREEN, and a break (dropping the level rule) turns it red; bugfix tests 66 passed; selfcheck OK. Behaviour eval on the six cases (blind Sonnet judge, `audits/2026-12-19-architect-prior-art-eval/runs/bugfix-1.12.0/`): caught 2/3 bad (was 1/3), refused 3/3 controls (was 0/3) — the rewriter picks rung 2 everywhere; landing rule not met, next step A/B choice. Version bump: minor.

## 1.11.0 — 2026-12-20

- **Why:** bugfix alone keeps judging its own structural causes local (0/3 on the 2026-12-20 rerun); the same agent made to read go-deeper first found the structural fix 2 of 2 times on the same cases.
- **Change:** step 1, before judging the cause: read base-workflow `go-deeper.md`, answer its four questions and the Altitude ladder in the «Diagnosi». Text only; `fix_gate.py` unchanged.
- **Measured:** mode B, six-case eval (docs/modules/polaris-harness/audits/2026-12-19-architect-prior-art-eval/runs/bugfix-1.10.1/README.md). Bugfix alone, no go-deeper: 0/3 bad cases caught, 0/3 controls refused. Agent made to read go-deeper first: old text 2/2 caught (c1, c3), new text 1/2, controls 0/1 refused in both. n is small; the new text showed no lift on bugs (preregistered bar not met), so its claim is limited to non-bug work, not yet measured there. Version bump: minor.

## 1.10.1 — 2026-12-20

- Phase ②: tdd-dev 3.0.0 proves GREEN and a caught production break in one `red_check.py prove`; the module suite stays stage `verde`. Text only; `fix_gate.py` still runs `verify` on the same log.

## 1.10.0 — 2026-12-20

- Sources by bug type: the repo contract gets `fonti` (bug type → checks with their command). Before code the lane posts one «Diagnosi» comment on the issue: each check of the symptom's types ticked with what it showed, then the cause `path:line`, the judgment and the fix chosen. No `fonti` → said in the comment, generic list. Source: owner 2026-12-20 («commenta l'issue con la causa, con i check di cose da verificare tipo per llm traces etc in base a tipo di bug»).

## 1.9.0 — 2026-12-19

- Step 1 starts **as-is first**: before any hypothesis, the real data as it is (traces, error logs, DB rows, flags, what is deployed, loaded and running), the symptom's population counted by outcome and by every candidate cause. Stage `causa` now requires `as_is` with its source and counts (a text without numbers is refused). The reporter's explanation and the agent's own are hypotheses until those counts back them; the effective state is checked, not the merged one.
- As-is, vertical domain (callers, sibling paths, domain rules) and lessons (vault, experiment index, failed attempts) run as parallel read-only subagents and are written in the issue before code.
- Anti-patterns: the reporter's explanation taken as the cause; a threshold, keyword or guard that hides the cause, or an owner question standing in for an unfinished fix.
- Source: owner 2026-12-19 («l'agent deve prendere tutti i dati as is, traces etc… così non pensa e crea debito tecnico»), and the case where «script fails → grafo» was taken as the cause while 400 of 481 production cases came from an unloaded dataset.
- Proof: `tests/test_fix_gate_as_is.py` (2 tests, RED on the 1.8.0 gate, GREEN); selfcheck 83 → 85 checks. Version bump: minor.

## 1.8.0 — 2026-12-19

- Step 1 ends with **judge the cause**: stage `raggio` now requires `struttura` (`locale | strutturale | gia-risolto`), `cercato` (what was searched: repo, deps, a standard, 1–2 mature open-source projects) and, when not local, `design` (the `architecture design` comparison: 3 fixes, the minimal patch one, one picked). The pick returns to `rosso`; its files join the breaker's perimeter only when written in the issue before `rosso`; a moved boundary still passes architecture's reversibility gate. Altitude (agent addition): name the class and whether a guard, test or detector would stop it, as one alternative, never extra scope. Source: owner 2026-12-19 («a volte risolveva dei bug mettendo delle toppe… più da architetto… evitare debito tecnico, fix fatti senza cercare se c'è già una soluzione»).
- Ruling: go-deeper's stop rule (more than two siblings, or meaning judged by matching words) is checked first and sends the bug to Full Lane; below it, a structural or already-solved cause stays here through `design` (`references/phases.md` item 6).
- Proof: `tests/test_fix_gate_struttura.py` (2 tests, RED recorded, GREEN, break red, suite green; logs `state/tdd/bugfix-struttura-*.jsonl`); selfcheck 76 → 83 checks; bypass B10. `invokes` adds `architecture`. Version bump: minor.

## 1.7.1 — 2026-12-19

- Stage 0: the bug's issue sits in the Bug/Debito queue, worked now and not by cycle; never linked to a story, only its priority and `domain:` label (replaces «linked to its story or scope»).

## 1.7.0 — 2026-12-19

- Stage 0: the bug's issue sits on the board as Tipo = «Bug/Debito», linked to its story or scope (issue-contract's rule; no board → a note). Step 4: a shortcut left is routed with `--kind debt`.

## 1.6.0 — 2026-12-18

- Step 4: side findings go through `issue-contract` `route.py --in-current-work no` (an issue for a reproducible bug, a comment on an open twin, else not kept); a question for a person is one line in the report. No bead is created directly.

## 1.5.0 — 2026-12-17

- Stage 1 recurrence counts the class: sibling issues and traces of the same defect, count and ids in `ricorrenza`. More than two, or a fix that judges meaning by matching words → stop before `rosso`, Full Lane to the PM or else the owner. Recall of base-workflow 0.9.0's go-deeper gate (owner 2026-12-16). Step 4 reworded in fewer lines, same rule. Version bump: minor.

## 1.4.0 — 2026-12-01

- New stage 0, Lane: `scripts/lane_check.py check` claims one bead per issue, so two agents sharing a
  Beads database do not fix the same bug. Only the issue number decides: another holder, another
  linking open PR, an assignee or the loop stops it. `release` frees the lane on every ending.
- `afk:eligible` stops others only when the loop can pick the issue; `afk:blocked` and `afk:poison` do
  not. On a closed issue, the holder can still finish its own linked PR. The holder is shown its
  release command. A bug filed as a bead is claimed with `bd` directly. Logins are compared without
  case, and a refusal over an assignee names the `--login` to use when working for that person.
- Failure: an interactive session and the loop fixed the same bug in parallel. Replaces #704, which
  also compared files and words and failed four reviews.
- Limits: unlinked PRs, duplicate issues and separate Beads databases are not caught.
- `bd` is now required unless Beads was never set up. Version bump: minor, from 1.3.2.

## 1.3.2 — 2026-11-25

- Points at `shipol` (was `ship`): the Polaris door was renamed to stop colliding with the host's /ship. Behaviour unchanged.

## 1.3.1 — 2026-10-25

- Output ends with a **Next:** line: the next skill, or STOP with who decides and the options to offer. Text only.
- Version bump: patch, from 1.3.0.

## 1.3.0 — 2026-10-24

- The 60-line form: `SKILL.md` is What it does · When · Steps · Output · Not for (56-line body);
  the previous body moved to `references/phases.md` (flow diagram, the twelve stages with their
  evidence, repo contract, anti-patterns).
- New step 3, the fix-loop breaker (from gstack `/qa` self-regulation): +15 per revert of your
  own fix, +20 per file changed outside the `raggio` perimeter, +5 for a fix touching more than
  3 files; above 20 the run stops, writes the score in the issue, sets `stato: bloccato` and asks
  the owner (`afk:blocked` when unattended). A step, not a script: it sits beside the existing
  4-red thrash breaker of stage `verde`, which is unchanged.
- New step 4: a defect found while fixing that is not this bug goes to `issue-contract` and
  becomes a bead with `discovered-from` (operating model §4), a GitHub issue only when that
  filter says so; a bug with no bead names its issue in the bead's description. A class-level hole becomes a lesson (`lesson_record.py`, model §7), not a
  ledger entry.
- Recurrence search also asks the agent memory (`ai-memory-retrieval`, skipped if absent). The
  blast-radius step, `references/phases.md` and check c4 name the code-graph verbs
  (references, call hierarchy), no harness tool.
- Evals: `evals/evals.json` removed — its four cases were already `eval/checks.json` c1, c3,
  c4, c6. New checks c7 (breaker) and c8 (side findings as beads); `eval/split/` added.
- `references/contract-template.yml`: comments in English; keys unchanged.
- `fix_gate.py` and `mutation.py` unchanged (behaviour frozen in this unit; their Italian
  messages and the Italian record fields are the gate's contract). `bugfix.toml` is not here: it
  waits for the Beads adoption tests.
- Version bump: minor, from 1.2.3. Spec: `docs/modules/polaris-harness/specs/2026-10-24-operating-model.md` (DEC-polaris-operating-model-001).


## 1.2.3 — 2026-10-24

- Baseline: the version this skill carried when the per-skill CHANGELOG became a gate (`_standard/check_skill_changelog.py`). Earlier history is in git.
