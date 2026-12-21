---
name: wait-what
description: "◇ Polaris — wait, what? The owner did not follow your last message: re-pitch it from scratch in plain words, with the context he is missing and the project's own domain words. Only the owner invokes it, never the model."
version: 1.0.0
user-invocable: true
disable-model-invocation: true
status: active
lifecycle: the last answer → the same answer re-pitched for a non-developer, nothing new added
invokes: []
invoked-by: human
io: the conversation so far → one re-pitch in the owner's language
---

# wait-what

## What it does

Your last message did not land. Say it again so the owner can act on it: where we are, what you
said, what he must do. Nothing new: no fresh work, no extra options, no tool call unless a word
needs checking in the glossary.

Donor: Matt Pocock's `wait-what` (mattpocock/skills, productivity), adapted: the owner reads
Italian and is not a developer, and the domain words come from our backbone (`DOMAIN.md`, `CONTEXT.md`), not a `GLOSSARY.md`.

## When

- The owner types `/wait-what` (or `wait-what`) after one of your messages. Only then.

## Steps

1. **Find the words.** The domain words are the repository's: `DOMAIN.md`, else `CONTEXT.md`, else
   `GLOSSARY.md` when a repo keeps one. Use those words, never the code's names. No file → plain
   words, and no term you would have to explain.
2. **Find the language.** `team/<login>/profile.yml` → `language:`; none → the language the
   owner writes in.
3. **Re-pitch, in this order:**
   - **Where we are**: one or two lines of context, the step before your message.
   - **What I said**: the same content, short sentences, one idea per sentence, active voice
     (the spirit of ASD-STE100 Simplified Technical English, in his language). No code names,
     paths, flags or IDs unless he must type them; an everyday comparison when the idea is abstract.
   - **What you do now**: one action, or «niente da fare».
4. **Check before sending.** Every sentence must make sense to someone who did not read the
   previous message. Cut every sentence that does not.

## Output

One short message: context, the re-pitch, the one next action. At most 12 lines.
**Next:** STOP. Wait for the owner.

## Where this goes

This skill produces: **none** (the answer only).

## Not for

- Answering a new question or doing new work: answer it as usual.
- Writing documents or PR bodies: `pr`, `ethos-write`.
