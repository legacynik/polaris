# Bypass-test — what bugfix must catch, and what fails without it

## The baseline (`fails_before`)

bugfix 1.17 gated twelve stages in `fix_gate.py`, and nobody ran them: on the product repo 0 of the
25 most recent closed `bug` issues carried a «Diagnosi» (measured 2026-12-21), and the 2026-12-19
fixes that went in badly went from issue to RED in minutes with no research and the decision
behind the bug left in several copies. A gate that the work can walk around is a declaration.

## The tests that must fail without the gates

| # | Bypass | What catches it |
|---|---|---|
| 1 | A PR on a `bug` issue opened with no «Diagnosi» comment on the issue | `pr/tests/test_controlla_pr_diagnosi.py`, `shipol/tests/test_pre_tool_hook_pr.py::test_a_pr_on_a_bug_without_its_diagnosi_is_refused` |
| 2 | A fix with no regression test seen red first | `tdd-dev/scripts/red_check.py verify` (RED, GREEN on the same test hash, a red break) |
| 3 | A test that stays green when the fix is reverted | `red_check.py break` turns it red or the proof fails |
| 4 | A PR body that leaves no next step for the following session | `pr/tests/test_controlla_pr_diario.py` |
| 5 | A fix through a copy of the decision instead of its owner, with the owner absent | not gated: the «Diagnosi» names owner and copies and the PR reviewer reads it (`references/triage.md`) |
