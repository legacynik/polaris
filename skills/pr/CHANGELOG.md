# Changelog — pr

## 1.7.2 — 2026-12-21

- Public-package hygiene, no behaviour change: product-repo and owner names removed from the changelog, a script comment and a test docstring.

## 1.7.1 — 2026-12-21

- **Why:** the diary rule and the «Diagnosi» gate (#801) would refuse `gh pr edit` or `ready` on PRs opened weeks before they existed (product-repo PRs #3634, #2985, #2984).
- **Change:** on edit/ready of a PR whose createdAt is before 2026-12-21T00:21:15+01:00 both checks are skipped, in the CLI (`--pr`) and in `shipol`'s hook; every other check and every new PR are unchanged. A createdAt that cannot be read keeps today's behaviour (check).

## 1.7.0 — 2026-12-21

- SNELLIRE-2: deleted the required «**Decisione richiesta:**» line and its check.

## 1.6.0 — 2026-12-21

- **Why:** on the product repo 0 of the 25 most recent closed `bug` issues carried bugfix's «Diagnosi»; the 2026-12-19 fixes that went in badly skipped it.
- **Change:** a PR touching a `bug` issue without a comment opening with «Diagnosi» is refused, in the CLI and in `shipol`'s hook on `gh pr create`, `ready` and `edit`. The rule stays bugfix's; this is its enforcement.
- **Measured:** 302 pr and shipol tests green; RED recorded, each break turned red; on live GitHub it flags product-repo PRs #3723 and #3682.

## 1.5.0 — 2026-12-21

- **Why:** the session diary depended on `/end`; on the product repo 1 of 20 sessions since 2026-12-19 left one (#801). Owner: «Apri la PR, il diario si scrive da solo».
- **Change:** the checker refuses a body without «## Cosa resta aperto» carrying a «Prossimo passo: …» line («niente» allowed); `shipol`'s hook already runs it on `gh pr create` and `gh pr ready`, so every PR is the diary of its session.
- **Measured:** 94 pr tests and 204 shipol tests green; RED recorded on the two refusals, each break turned red.

## 1.4.3 — 2026-11-25

- Points at `shipol` (was `ship`): the Polaris door was renamed to stop colliding with the host's /ship. Behaviour unchanged.

## 1.4.2 — 2026-10-25

- Public-package clean (C5): fixtures carry a neutral owner and repo (`acme-owner`, `acme/acme-api`, `qa@example.com`) and `senza-skill.md` is renamed `no-skill.md`. Same verdicts, same tests.

## 1.4.1 — 2026-10-25

- Output ends with a **Next:** line: the next skill, or STOP with who decides and the options to offer. Text only.
- Version bump: patch, from 1.4.0.

## 1.4.0 — 2026-10-24

- Rewritten to the 60-line form; the template and title rules moved to `references/template.md`,
  step details, proof, risk, voice and gotchas to `references/writing.md`. Checker unchanged.
- `tests/test_controlla_pr.py::test_c1` reads the template from `references/template.md` (RED
  recorded with `red_check.py` before the move).
- New `eval/` (prompts, checks, train/test split). Description names its deps (gh, python 3).
- Version bump: minor, from 1.3.0. Spec: `docs/modules/polaris-harness/specs/2026-10-24-operating-model.md`.

## 1.3.0 — 2026-10-24

- Renamed from `pol-pr` to `pr` (plain names, "Polaris" in the description); directory, `name:`, chain fields, body references, scripts and tests follow.
- Version bump: minor (rename), from 1.2.0. Plan: `docs/modules/polaris-harness/plans/open/2026-10-24-skills-lab-and-public-repo.md`.
