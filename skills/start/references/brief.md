---
title: start — the brief a human reads
description: The five-row table, what feeds each row, and a worked example. Read before rendering the brief.
status: active
---

A brief a human reads in ten seconds, not a dump. Plain words in the profile's `language:`, never
in a code fence. One header line, one two-column table of at most five rows, then at most one
question. Every script line is read and translated: no signal code (`PRIORITIES_STALE`,
`FOLLOWUP_DUE`), no session id, no verbatim line reaches the table. Only PR and issue
numbers survive, because the reader can click them.

| Row | What goes in it |
|---|---|
| 📍 Where you are | repo and branch |
| 🕐 Last work | the newest checkpoint or `RECENT` line, one plain sentence |
| ⚠️ Problem | one blocker: focus and handoff disagree, the order is stale, the branch mismatches. No blocker → drop the row |
| 👉 Next step | one concrete action from the handoff, reconciled with the week's file; no handoff → derive it and say no checkpoint exists |
| 🧹 Backlog | counts only (expired follow-ups, unlabelled issues, cockpit due for a rewrite). All zero → drop the row |

The current cycle (`board_cycle.py`: `CYCLE`, `STORY`, `SCOPE` lines) follows the table in place of the
cockpit's lanes: one bullet per story In ciclo with its owner and status, its scopes nested under it;
`BOARD none` → nothing about the board. `QUEUE*` lines (the founder queue) follow the table as plain bullets. Everything else stays out until asked ("show the signals" → the raw
lines, verbatim). Implementation waits for an explicit request.

Example (`language: it`):

> Lunedì 2 novembre — `_polaris` su `main`
>
> | | |
> |---|---|
> | 📍 **Dove sei** | `_polaris`, branch `main` |
> | 🕐 **Ultimo lavoro** | Product: fix dei prezzi nel Learning (PR2280), mancano i controlli di rilascio |
> | ⚠️ **Problema** | Le priorità hanno 14 giorni e dicono ancora «cockpit», ma sei all-in sul prodotto |
> | 👉 **Prossimo passo** | Chiudere i controlli di rilascio di PR2280 |
> | 🧹 **Arretrati** | 11 promemoria scaduti — te li elenco se vuoi |
>
> Partiamo da PR2280?
