# Changelog — start

## 1.37.1 — 2026-12-21

- Public-package hygiene, no behaviour change: names and logins removed from references, tests and history; `gbrain_context.py` reads its key file, URL and per-repo cards from `~/.config/polaris/gbrain.json` (or `POLARIS_GBRAIN_CONFIG`), the default key path is `~/.config/polaris/gbrain-session-start.key`, and a repo with no mapping uses its own name; `pm_priorities.py` names the tracker repo from `config.yml`; the two duplicated rules now live once (`close.md` points to `first-use.md`, `beads-mode.md` split).

## 1.37.0 — 2026-12-21

- `resume_paths.sh` prints `DIARY`, the newest session diary in either shape (one file per session,
  `<date>-<HHMM>-<sid8>.md`, beside the old daily files); step 4 reads `$DIARY`.

## 1.36.0 — 2026-12-21

- Diary file restored at owner's request (2026-12-21): planning sessions without a PR need it; the PR body stays the diary for code work.
- The brief reads both the newest session diary and each PR's «Prossimo passo» (`prossimi_passi.py` stays).

## 1.34.0 — 2026-12-21

- **Why:** 1 of 20 product sessions since 2026-12-19 left a diary; since pr 1.5.0 every PR body carries «Prossimo passo» (#801).
- **Change:** step 5 runs `scripts/prossimi_passi.py`: your open PRs (any age) and merged ones of the last 3 days, each with its next step; an open PR without one is named. GitHub unreachable → `UNKNOWN github`, exit 0.
- **Measured:** 5 behaviour tests, RED recorded and each break red; on a product repo it lists 4 open PRs, 1 with its next step.

## 1.33.0 — 2026-12-20

- The SessionStart brief is the lane in about 250 tokens (slice 8): PRs, next, last decision, close
  reason, a description only when it is not `next`, the newest checkpoint's next when it differs, the
  notes' tail, the last two plain comments, memories keyed to the lane or repo. Worktree path, footer
  and checkpoint JSON are gone. Re-measured in the bake-off folder.

## 1.32.0 — 2026-12-20

- Automatic resume (decision 2026-12-20, Beads the only session memory): a SessionStart hook prints the
  lane bead of this worktree or branch plus Beads' memories (`scripts/lane_brief.py`, ~1 s, no
  `pm_priorities.py`), chosen by a measured bake-off (`docs/modules/polaris-harness/audits/2026-12-20-session-resume-bakeoff/`).
  `/start` stays for the full brief; nothing depends on running it.
- `pm_mode.py`: a clone or worktree of the vault without a Beads database answers
  `PM_MODE=beads vault=<v>` and runs `bd` in the resolved vault, never in the clone.

## 1.31.0 — 2026-12-19

- `board_cycle.py`: a story with Stato story = Fatta (story 3.0.0: In ciclo → Fatta) waits on nobody, like the older Rilasciata and Non scelta.

## 1.30.0 — 2026-12-19

- A `lanes: scope-issue` repo resumes from its rows `_polaris/lanes/*.md` on main and the scope issue's
  handoff comment, never a vault lane bead (end 1.41.0).

## 1.29.0 — 2026-12-19

- `board_cycle.py` prints `PENDING` lines after the cycle (also on a board with Tipo but no Ciclo): each open story's first unticked Percorso step and whom it waits on, and every story labelled `story-proposta`; at most ten. Done, Rilasciata and Non scelta stories are skipped; Windows line endings are read. The brief shows them first, so nobody chases a pending owner answer.

## 1.28.1 — 2026-12-18

- `week` is retired (the cycle view is the board, shown here): the Not-for line no longer routes to it.

## 1.28.0 — 2026-12-18

- `board_cycle.py` (new, tested with a fake gh): on a repo whose board has `Tipo` and `Ciclo` (found with `gh project field-list`), the brief shows the current cycle — stories In ciclo, their scopes (sub-issues), owner and status — in place of the cockpit's lanes. No board or no such fields → `BOARD none reason=…`, and the older view stays.

## 1.27.0 — 2026-12-15

- Beads mode: the brief ends with `BACKLOG <repo> (<date>)` and the backlog agent's five digest lines
  (in, out, blocked, P0, top) for each product repo, read from `polaris_kb/machine/backlog/<repo>/digest.txt`;
  a product session shows only its own repo (lane-pm plan phase 7).

## 1.26.0 — 2026-12-13

- Resume from the last successful phase or pre-compaction snapshot.
- Beads mode: `/start` shows at most ten compact lane rows, ordered in-progress, overdue, then due,
  and reports how many remain in the full cockpit page.

## 1.25.0 — 2026-12-15

- `pm_brief.py` ends with one `GIT` line: last night's main-checkout alignment
  (`~/.polaris-git-igiene/summary.txt`, written by `hooks/wt_autoclose.py --all`): mains aligned, archived,
  skipped and why, merged worktrees closed. `GIT STALE …` past 36 h, `GIT UNKNOWN …` when the job never
  wrote one. Tests: `tests/test_pm_brief.py::GitMorningLine`.

## 1.24.0 — 2026-12-10

- Step 6 also prints the founder's calls of the last 48 hours: gbrain's native `list_pages {source_id: kb,
  slug_prefix: human/calls/, where: {date: [today, the 2 days before]}}`, newest first, at most 10 lines of
  date, title and `kb:<slug>`; `none` when there is none, `UNKNOWN gbrain calls: <reason>` when the listing
  fails (the cards still print). It filters on the call's frontmatter `date`: `get_recent_salience`,
  `list_pages sort=updated_desc` and `delta` key on the sync time, so a re-synced October call read as new.
  One timeout budget for both calls. Titles only: a call summary can name customers.

## 1.23.0 — 2026-12-10

- Step 6: `scripts/gbrain_context.py` calls gbrain's `context_pack {entities, budget_tokens: 1500}` for
  the cards of the repository in play (origin remote → `Polaris,Beads`, a product card, `Hermes,…`)
  and prints its block, or `UNKNOWN gbrain: <reason>` (unreachable, key missing, refused); exit 0
  always. ADR 0003's condition is met: customer memory left the shared sources for `clienti`, and the
  dedicated session-start key cannot read it (hermes-agent-os plan 2026-11-29 §2c, Fase 4).

## 1.22.0 — 2026-12-10

- The ContextPack is retired (ADR 0003): no `PACK:`/`AREA:` lines in the brief, no `session_gate.py
  open`, no compaction hook (`install_settings.py`, `templates/settings.team.json`,
  `references/compaction.md`, `references/two-stage-brief.md` removed). `session_gate.py` keeps
  only `vault`. gbrain `context_pack` is not wired in: it has no source filter yet, and the
  shared source carries customer memory.

## 1.21.0 — 2026-12-09

- `pm_mode.py` fails closed: with the vault marker set and bd missing or failing it prints
  `PM_MODE=error reason=<why>` and exits 2, never `PM_MODE=markdown`; the skill stops on it.

## 1.20.0 — 2026-12-09

- Beads mode: `pm_priorities.py` prints the work order computed at read time (≤ 7 lines, each with its
  source id and why; a failed source prints `UNKNOWN <source>`), in place of the stored cockpit priorities.
- `pm_mode.py`: `PM_MODE=product-beads vault=<V> repo=<R>` for a product repo beside a beads vault.

## 1.19.0 — 2026-12-06

- Product repo beside a beads vault: last work comes from `pm_session.py last --repo`, and the vault's
  LAST ignores repo-scoped session beads (founder 2026-12-06).

## 1.18.1 — 2026-12-01

- Beads mode reference: `end` step 10 also rakes the lessons, through a PR and the normal gate.

## 1.18.0 — 2026-12-01

- Beads mode: `pm_brief.py` adds `NEXT`, the next step of the newest checkpoint, read from one `bd export`.
  No checkpoint, no line; a failed read says `NEXT unreadable` and the rest of the brief still prints.

## 1.17.0 — 2026-12-01

- Beads mode: `scripts/pm_mode.py` (vault marker `pm: beads` + a working bd) picks it; the resume set
  and signals become `scripts/pm_brief.py` (waiting on the founder first, overdue, top 3, mine, last
  session note; `PM_ERROR`, never an empty brief). Markdown mode unchanged. `references/beads-mode.md`.

## 1.16.0 — 2026-11-03

- The brief is for a human: one header line, a five-row plain-language table (where you are, last work,
  problem, next step, backlog counts) and at most one question; signal lines are translated, never
  dumped, and print verbatim only on request. `references/brief.md` carries the rows and a worked example;
  `references/resume-set.md` Step 4 points to it; eval c3 follows. Founder 2026-11-02 on the old
  four-section dump: «che brodello… serve una tabellina carina e roba scritta semplice».

## 1.15.4 — 2026-10-26

- The legacy-hook fixture in `install_settings.py` drops its `|| true` tail: install keys on the
  script name, so the test is unchanged and the `nonconforming.allow` excuse is gone (promotion gate).

## 1.15.3 — 2026-10-25

- `end` absorbed `update`: the session `start` opens is checkpointed and closed by `end`; description, Not-for line, references and the repo-contract templates (`README.md`, `state/current.md`, `state/todos.md`) name `/end checkpoint` instead of `/update`. `_brief_parts.py` and `_cockpit_signal.py` import the state scripts from `end/scripts/`.

## 1.15.2 — 2026-10-25

- Public-package clean (C5): CHANGELOG provenance names the public package repo, not its owner login.

## 1.15.1 — 2026-10-25

- Follows the rename `implement` → `implement-plan` (references, `invoked-by`, eval tuples). Text only.
- Version bump: patch, from 1.15.0.

## 1.15.0 — 2026-10-24

- Rewritten to the 60-line form (`## What it does` · `## When` · `## Steps` · `## Output` ·
  `## Not for`), with `lifecycle`, `io`, `status: active` and the ◇ description; the old steps live
  verbatim in `references/first-use.md`, `resume-set.md`, `compaction.md`. `reference/` renamed
  `references/` (`voice.md`, `two-stage-brief.md`). Brief headings in English (Remember, Signals).
- States that the context pack is optional and that memory is the agent memory (ai-memory), never
  read at start.
- Scripts: every one has a real `--selfcheck`; the compaction hook template is silent when the
  reinserter is absent and visible when it fails (`session_gate.py reinsert` passes its exit code
  through, RED `.rosso/b6a-compaction-hook.jsonl`); `resume_paths.sh` fixture no longer carries a
  vault directory name (public package repo issue 5).
- New: `references/bypass-test.md`, `eval/` (11 trigger cases, 3 checks, split), `tests/`. Plan unit B6a.

## 1.14.3 — 2026-10-24

- Imported into polaris-os `skills-suite/` from the public package repo at 8fdfee9 (`polaris/skills/start`).
- Version bump: patch (import), from 1.14.2. Plan: `docs/modules/polaris-harness/plans/open/2026-10-24-skills-lab-and-public-repo.md`.
