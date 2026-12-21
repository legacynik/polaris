---
title: bypass-test — wait-what
description: The ways the re-pitch gets skipped or faked, and what refuses each.
status: active
---

# Bypass cases

## B1 — the model calls it by itself

Refused by the frontmatter: `disable-model-invocation: true` (Claude Code) and
`agents/openai.yaml` `allow_implicit_invocation: false` (Codex). Only the owner's `/wait-what` starts it.

## B2 — the re-pitch becomes new work

Out of contract: step 3 says the same content, nothing new. A re-pitch that adds options, runs tools
or changes the plan is a defect the owner sends back with `/wait-what` again.

## B3 — the same jargon again

Step 1 takes the words from `GLOSSARY.md`, `DOMAIN.md` or `CONTEXT.md`, and step 3 forbids code names,
paths and IDs unless the owner must type them; step 4 cuts every sentence that needs the previous
message to make sense.
