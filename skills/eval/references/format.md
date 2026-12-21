# Skill evals — the one format and its runner

Every skill in the lab carries its eval in the same shape, and one runner reads it:
`_standard/eval_run.py`. The method — when to measure, how to trust a judge, how to run a loop
or a release gate — is the `eval` skill (`eval/SKILL.md`, `eval/references/`).

## The format

```
<skill>/eval/prompts.json        trigger cases
<skill>/eval/checks.json         behavioural assertions
<skill>/eval/split/train.json    the cases you may tune on
<skill>/eval/split/test.json     the cases you decide on (never tuned on)
```

`prompts.json` — `{"skill": "<name>", "cases": [...]}`, at least 8 cases with both polarities.
Each case: `id`, `should_trigger` (bool), `kind` (`explicit` | `implicit` | `contextual` |
`negative`), `prompt`; optional `tuple` and `note`. Should-not cases are decoys from the
adjacent skills that legitimately own similar wording. Prompts may stay Italian where they model
a real user. Extra top-level keys (`dimensions`, `coverage`, …) document how the cases were
built.

`checks.json` — a list, at least one: `id`, `category` (`outcome` | `process` | `style`),
`assertion`, `cmd`. `cmd` is a shell command, run from the skill directory, that decides the
assertion (pytest, a selfcheck, a grep on `$REPLY`); `null` means a judge decides it against a
transcript of a run.

`split/` — two lists of cases (or ids) from `prompts.json`, disjoint.

Other files under `eval/` (past runs, receipts, baselines) are kept and ignored by the runner.

## The runner

```bash
python3 skills-suite/_standard/eval_run.py --dry-run                 # whole lab, stub judge, $0
python3 skills-suite/_standard/eval_run.py --dry-run --skill eval    # one skill
python3 skills-suite/_standard/eval_run.py --skill X --backend harness          # you judge, $0
python3 skills-suite/_standard/eval_run.py --skill X --backend openrouter --model vendor/model --pilot 3
python3 skills-suite/_standard/eval_run.py --skill X --backend openrouter --model vendor/model --split test --bar 0.9
python3 skills-suite/_standard/eval_run.py --skill X ... --compare published/report.json   # release gate
python3 skills-suite/_standard/eval_run.py --skill X ... --transcript run.md   # grade the checks
```

- **Trigger cases** are judged with the whole lab catalog as decoys: would an agent pick this
  skill, among all of them, for this message?
- **Checks** with a `cmd` are counted as deterministic and run by their own command (CI or
  pytest); checks with `cmd: null` are judged only when `--transcript` gives a run to judge.
- **Judge backend** is a setting, never a default: `--backend` / `--model`, or
  `EVAL_JUDGE_BACKEND` / `EVAL_JUDGE_MODEL`.
  - `harness` — writes `requests.jsonl`; the current agent answers `{"id", "answer": "yes"|"no"}`
    per line; rerun with `--answers FILE`. $0.
  - `openrouter` — needs `OPENROUTER_API_KEY`. Refuses the GPT family, bare ids and routers
    (GPT runs only on the ChatGPT subscription; the same guard the agent fleet uses).
  - `typesafe-jev` — needs `TYPESAFE_API_KEY`; a System One `noul` question per item, so each
    answer carries its probability.
- **Spend gate**: a metered full run refuses to start without a `--pilot N` (1–10 items, spread
  across skills and polarities; an errored pilot writes no receipt) receipt for the
  exact backend, model and items; the pilot prints the projected cost. `--max-usd` is a stop
  rule during the run.
- **Output** in `--out` (default `.eval-runs/`, never committed): `report.json` (per skill: n,
  accuracy, TPR, TNR, flips, verdict), `items.json` (per item), `pilot-<config>.json`.
- **Verdicts**: `STUB` (dry run — nothing judged, rates blank), `FORMAT` (the files break the
  format), `ERROR` (a judge reply could not be read), `BELOW_BAR`, `REGRESSED`, `OK`,
  `NO_EVAL` (the skill has no `eval/` yet; listed as coverage, not a failure).
- Exit: 0 ok · 1 format defect, judge error, below bar, regression or stop rule · 2 usage or
  refusal · 3 harness answers pending.

Keys are read from the environment only, sent as a request header, and never printed or written.
