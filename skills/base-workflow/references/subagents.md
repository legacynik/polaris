# Subagents

The panel that owns the work spawns them; review, breaker, walk and Codex never get panels of their own.
- **When:** a skill asks for fresh context (a plan task to build, review, breaker, walk, Codex), or a read is far larger than its answer (explore, triage a script-built pack). Else work in the panel.
- **Which, in this order** on one lane, each step on the head the previous one left:
  explore → implement → suite → review ∥ breaker → walk.
  1. Explore (Full Lane; the Fast runner profile denies it): `eval-explorer` (read-only, Serena). The built-in Explore runs on the session's model and skips `AGENTS.md`.
  2. Implement: `lane-implementer-backend` or `lane-implementer-frontend`, by the task's owned paths; one task each, RED first.
  3. Suite: `lane-suite` on the implementer's head; `GREEN` goes on, `DEFERRED_TO_CI` goes on marked pending in the PR (never as passed), anything else back to 2.
  4. Review ∥ breaker: `lane-reviewer` and `lane-breaker` on the same SHA.
  5. Walk: `lane-real-tester`, when the customer sees the change.
  Off the line: `codex-reviewer` when shipol says codex is due; `lane-prompt-dryrun` before shipping words a model reads; `lane-triage` over a script-built pack.
- **Model:** each file above pins model and effort; name the agent, never a `model`. A repository without these files: `general-purpose` with `model` named (omitted, it inherits the session's).
- **How many:** at most 3 at once on a lane. Parallel slices of a plan are `implement-plan`'s loop and merger, not this list.
- **Brief:** ≤ 15 lines: outcome, inputs as paths and the SHA, owned paths, the reply's shape, a `NONCE`.
- **Trace:** each writes `.lane/<sha>/<agent>-<n>.json` (agent, `agent-<id>` found by its nonce, model, sha, verdict); no file on that sha is no pass.
