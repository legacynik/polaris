---
name: base-workflow
description: ◇ Polaris — The router. On any request that touches code or the tracker (an idea, "add X", "fix Y", a traceback, "open the PR", "track this", "aim higher"), name the case and the skill that owns it, and when a skill ends name the next step of the cycle. Use at the start of work and after every skill ends.
version: 1.1.1
user-invocable: true
auto: true
lifecycle: writes nothing of its own — the case and the next step are stated in the conversation; every artifact belongs to the skill it names
invokes: []
invoked-by: [human]
io: in - a request that touches code or the tracker, or a skill that just ended → out - the case and the skill that owns it, or the next step of the cycle, or a STOP with the options
status: active
---

# base-workflow

## What it does

The router: it names which step comes next. The cycle is `grill` → `story` → `plan-area` → `implement-plan` →
`shipol`; `grill`, `tdd-dev` and `review` are helpers any step may call; a bug goes to `bugfix`.

## When

- A request touches code, a plan or the tracker; a skill just ended; or you resume (the plan file's `status:`, the epic in `bd`).

## Steps

1. **Name the case and its skill.** Before `grill`, `bugfix`, `plan-area`, `tdd-dev` or
   `prompt-engineering`, answer `critic`'s go-deeper prompt (`critic/references/go-deeper.md`)
   where the work is tracked.

   | Case | Skill |
   |---|---|
   | an idea, a vague feature, a story to scope | `grill` |
   | a customer need (call, message, voice note) | `story` |
   | a bug, a traceback, an error report | `bugfix` |
   | scoped Medium or Large work | `plan-area` |
   | an accepted plan, slices poured | `implement-plan` |
   | one small clear change | a bead → `tdd-dev` |
   | design or code against a library, framework, API or external service | `source-driven-development`, citing the official docs |
   | work finished, "open the PR" | `shipol` |
   | a decision, a boundary or contract that moves | `/architecture decide` (`design` first when options are open) |
   | track it, for later | `issue-contract` |
   | words a model reads | `prompt-engineering` → `eval` |
   | "aim higher" | `/be-ambitious` |

2. **When a skill ends, name the next step**:

   | After | Next |
   |---|---|
   | `grill` | `grill` sizes it: a customer need → `story` · Large → `prototype` → `plan-area` · Medium → `plan-area` · Tiny → a bead → `tdd-dev` · Bug → `bugfix` |
   | `story` (a yes at `decidi`) | the story issue is the spec → `grill` on its size, then as above |
   | `prototype` | `plan-area` reads the verdict; a verdict that kills the scope → `grill` |
   | `plan-area` | `critic` → pour → `implement-plan` |
   | `implement-plan` | its last line `<promise>COMPLETE</promise>` → `shipol` on the integration branch (`build/<plan-name>`) |
   | `tdd-dev`, `bugfix` | `shipol` |
   | `shipol` (merged) | with a plan file → `plan-area` close |
   | `issue-contract` | `bugfix` · `plan-area` · `tdd-dev` |

3. **Subagents**: the panel that owns the work spawns them; which comes next on a lane: `references/subagents.md`.

## Output

The case and its skill, then each next step or STOP. Routing is measured by `eval/chain_probe.py` on `eval/chain_cases.json`.

## Where this goes

This skill produces: **none** — each step's evidence is written by the skill it names.

## Not for

- Doing a step's work, or restating its rules: the step's own skill owns both.
- A typo, a doc line, a config value with no behaviour: edit it directly.
- Branch, commit and PR mechanics: `git-power`, `shipol`.
