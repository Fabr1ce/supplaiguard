# Status

This page separates what is tested, what is implemented but never run live, and what is only planned. The evidence is the specs' task lists (`.kiro/specs/*/tasks.md`), the test suite (re-run on 2026-12-03: 921 scanner tests with `scanner/.venv/bin/python -m pytest`, 367 Playground tests with `npx vitest run` in `playground` and 285 Worker tests in `playground/worker`, all passing) and `git log`. Some task checkboxes in `.kiro/specs/supplaiguard/tasks.md` lag behind the code (for example task 22.1 is unchecked, but the `propose-fix` job exists in `demo-triage.yml`). Checked boxes today: supplaiguard 75 of 114 (plus 8 marked `[~]` and 1 marked `[-]`), scan-github-repo 33 of 38, kiroween-improvements 7 of 41, reasoning-demo 2 of 28. Where the boxes and the code disagree, this page follows the code and says so.

## Implemented And Tested

| Capability | Evidence |
|---|---|
| Deterministic scanner: MCP, agent and skill rules, OSV dependency checks, suppressions, reports, exit codes | `scanner/tests/test_properties.py` (property-based tests with Hypothesis) and the other files in `scanner/tests/`. Tasks 20.1, 20.7, 20.8, 21.1. |
| Input guard, injection detector, `wrap_untrusted` | `test_sg_guard.py`, `test_scan_injection.py`. Scan-github-repo tasks 2.x. |
| Hardened shallow clone and `--github` | `test_github_fetch.py`, `test_github_fetch_clone.py`, `test_github_cli.py`. A hostile repository is tested end to end through a local fixture (`test_hostile_repo_end_to_end`). |
| Agent permission policy (read-only roles, scoped writes, denied merges and pushes) | `scanner/tests/test_agent_policy.py`. Tasks 33.1, 33.2. |
| Fix gate | `test_fix_gate.py`. |
| Sanitized evolution report | `test_evolution_report.py`. |
| Results site builder | `test_build_site.py`. |
| Workflow policy checks (permissions, pins, wrapped findings, draft only) | `test_scan_repo_workflow.py`, `test_agent_policy.py`. |
| Workflow expression lint | `test_workflow_expressions.py` rejects functions GitHub does not support in `${{ }}`. |
| Learn, local part (`--history`, `--learn-report`) | Tasks 34.1 to 34.3, property tests. |
| Text report | Task 32. |
| Global install script | README status line and `install.sh --dry-run`. |
| Playground Worker validation, limits, results shaping, scan by URL, private demo (dispatch, run lookup, counts-only results) | `playground/worker/test/*.test.ts` (8 files, mocked GitHub). Kiroween tasks 9.2, 9.3. |
| `uv.lock` and `poetry.lock` parsing (registry packages only, bad TOML is an error, Python 3.10 reports them as not checked) | `test_python_lockfiles.py`. |
| Reusable `remediate.yml` policy (pinned actions, wrapped findings, draft only, write token only on push and PR steps, guard against stacked fix PRs and re-fixing a fix merge, opt-in `allow-major`) | `test_remediate_workflow.py`, `test_fix_gate.py`. |

## Ran Live On GitHub

| Capability | Evidence |
|---|---|
| Reusable scan through `self-scan.yml` | Task 20.5: first real run on PR #3 verified inputs, SHA fetch, summary, artifact and the failing gate. It exposed a `bash -e` bug that tests had missed, since fixed. The post-merge check that a push to `main` passes is still listed as open. |
| Headless agent triage | Task 20.6a: two live runs of `scan.yml` on 2026-11-15 (the first failed on the install step, the second passed). Since then every Demo triage run triages with Kiro, for example run 47143540952, and the Playground shows its attack paths. |
| `scan-repo.yml` by manual dispatch | [Run 45071479996](https://github.com/Fabr1ce/supplaiguard/actions/runs/45071479996), `workflow_dispatch` on `main` at commit `45a6b33`, 2026-11-22. The single job `scan` succeeded in about 10 seconds. Steps: Validate inputs, Check out SupplAIGuard, Set up Python, Scan, Publish job summary, Upload report, Gate. Verified through the public GitHub API. The report contents were not inspected, so this page makes no claim about the repository scanned or its findings. Task 9.2 of scan-github-repo (two public repositories, one with findings and one without) stays open. |
| `propose-fix` in `demo-triage.yml` (draft PR from the Remediation agent) | [Run 46225597911](https://github.com/Fabr1ce/supplaiguard/actions/runs/46225597911), launched from the Playground on `vulnerable-ai-app`, 2026-11-29. The job "Propose Fix (Draft PR)" opened PR #18 (`supplaiguard/fix-46225597911-vulnerable-ai-app`), `self-scan` ran on it (run 46225711271), and a person merged it at 04:45 UTC (push scan run 46226198770). The quality of the fix was not reviewed here. |
| `demo-triage.yml` and the Pages results site | README: "Used by the demo site since the Pages commits in PR #6 and #7". Commits `172d3b7` and `39b91e5`. |
| Playground Worker launching real runs, with the remediation option | The deployed Worker answers `/api/health`. Launches recorded as `pg-*` run names, for example `pg-5fbe648cb34b` (run 46225597911, draft PR #18) and `pg-c6bcf27d48a8` (run 46973322533). Its limits answered live: "hourly launch limit" and "daily remediation limit". |
| Playground scan by URL | Run 46227040305 scanned `opena2a-org/damn-vulnerable-ai-agent` from the Playground, 2026-11-29. |
| Private demo and `remediate.yml` | `Fabr1ce/ledgerlight` calls `scan.yml` and `remediate.yml` pinned to `8c24e1a`. On a push to `main` (run 47030245464, 2026-12-02) the fix job opened draft PR #1 there. The re-scan was complete with outcome `fixed`: the AGT findings and 6 dependency findings were cleared, and 0.71 Kiro credits were used. Still open: the five MCP findings (see Gaps) and two major bumps that need approval. Earlier runs (46970390301, 46973322533) opened no PR because Kiro's agent-config upgrade left `.bak` files; fixed in PR #37. |
| The whole loop: fix PR, approved merge, learn PR, Learner review | Ran live end to end twice on 2026-12-03. First: Playground fix run 47040734661 opened fix PR #50, a person approved and merged it, `report-fix.yml` (run 47041758942) opened learn PR #51, it was merged, and `learn-review.yml` (run 47042116590) decided NO CHANGE on too little data. Second, after the fixture-gap rule: Demo triage run 47143540952 opened fix PR #63, approved and merged at 15:58 UTC, learn PR #64 merged at 16:02 UTC, and `learn-review.yml` run 47145836437 opened issue #65 proposing regression fixtures for AGT-001, AGT-004, SKL-002, SKL-004 and SKL-005. |
| `report-fix.yml` through `self-report-fix.yml` | Ran on merged fix PRs in this repository. Each run found the next problem, and each is fixed: no approving review (by design, PR #28), matching that ignored the file (PR #32), App permissions not accepted (a setting), and the push had no credentials (PR #40). Since then learn PRs #51 and #64 opened and were merged. |

## Implemented But Never Run Live

| Capability | Why it is unproven |
|---|---|
| Full interactive coordinator run | Tasks 13.3, 13.4, 13.7, 19.2 and 33.5 are open: write prompts, verification honesty, the `Stop` hook review and the branch and pull request flow were never observed live. |
| Dependabot behavior assumptions | Task 20.2 spike is open. |

## Planned Or Not Started

| Item | Evidence |
|---|---|
| Turning evolution reports into rule or skill changes automatically (R17.2, R17.5) and an acceptance gate. A read-only review that proposes changes for a person exists and ran live (`learn-review.yml`, the `supplaiguard-learner` agent, issue #65) | Task 25.3. Merged reports are in `evolution/reports/`. |
| Kiro GitHub app for review comments on fix PRs | Task 22.3. |
| `--baseline FILE` for new versus fixed findings | Task 20.9. |
| A scanner-side attack path module (`scanner/attack_paths.py`), a recorded run, an in-browser scanner spike, a status JSON | `.kiro/specs/kiroween-improvements/tasks.md` tasks 1 to 8 are unchecked. The Playground already draws an attack-path graph from the findings and the triage (`playground/src/services/attackGraph.ts`, PR #60). |
| Reasoning demo scenarios (`demo/seance-gateway` ground truth, scorer) | `.kiro/specs/reasoning-demo/tasks.md`: 2 of 28 boxes checked (the feasibility tasks). `seance-gateway` has source files and is a choice in `demo-triage.yml`. The private Ledgerlight demo took over the role of a hidden-answer scenario. |
| Submission material (video, write-up, blog post) | Tasks 28 to 31. |
| Re-verification of the OWASP ASI names against genai.owasp.org | Scan-github-repo task 2.6. |
| Pinning the Kiro installer to a checksum | A TODO in the workflows. |

## What This Page Could Not Confirm From The Repository

- Whether the Cloudflare Worker is deployed and which Pages and Worker settings are in place.
- Whether repository secrets and variables (`KIRO_API_KEY`, `PLAYGROUND_API_URL`, the GitHub App secrets) are set.
- The current content of the live Pages site.

## Added After The 2026-11-29 Run

| Item | State |
|---|---|
| `self-report-fix.yml`: this repository calls `report-fix.yml` when a `supplaiguard/fix-*` PR merges | Ran live: learn PRs #51 and #64. Needs an approving review on the fix PR. The variable `SG_EVOLUTION_OPT_IN` is `true` and the App id is stored as the variable `SG_APP_ID`, so the workflow reads `secrets.SG_APP_ID \|\| vars.SG_APP_ID`. The secret `SG_APP_PRIVATE_KEY` is set. |
| `hooks/pre-commit`, `hooks/install-git-hook.sh`, `.pre-commit-config.yaml` | Tested in `test_precommit_hook.py`, and run by hand against the real scanner in a scratch repository (a commit with `autoApprove: "*"` was blocked). Not installed on this repository. |
| Learn PR not opened after PR #23 | Cause found and fixed: the whole-repository scan listed 4 GIFs over 5 MB as "oversized files skipped", which marked the after-scan incomplete, so the report outcome was `unverified` and no learn PR opened. Images and other binaries no longer count as a coverage gap. Replaying the before and after scans of the PR #23 merge with the fixed scanner gives outcome `fixed` (4 findings cleared). Not yet run on GitHub. |
| Full mode of the pre-commit hook, `install.sh --git-hook`, and the Kiro `PreToolUse` commit gate (`examples/kiro-hooks/scan-before-commit.json`) | Tested with a fake scanner and a fake `kiro-cli`. While briefly enabled in this repository the Kiro hook blocked real commits through the real scanner (the demos are vulnerable on purpose, and it also over-matched the commit words inside other commands, since fixed), so it ships as an example, not enabled here. The real coordinator run inside a commit was not exercised. |
| Playground: attack paths card ("Where Kiro went beyond the scanner"), verification card shows the scanner re-check when a fix was requested, a remediation stage in the timeline, headline "Watch Kiro find vulnerabilities and fix them" | `triageSections.test.ts` and type check. The triage prompt in `demo-triage.yml` now asks for `## Attack paths` and other fixed headings. Not viewed in a browser, and attack paths appear only for runs made after this workflow change. |
| Windows: `install.ps1`, `hooks/install-git-hook.ps1`, Git Bash and path handling in the hook, UTF-8 file I/O in the scanner | `windows.yml` passed on `windows-latest` (run 46807814441): scanner tests (POSIX-only cases skipped with reasons), a demo scan, the installer with dry run, install and uninstall, and the hook blocking a risky commit under Git for Windows. It found and fixed a bug where `install-git-hook.ps1` wrote the hook into the wrong repository. Not checked: a real `kiro-cli` on Windows, and the agents' `python3` shell rule there. |
| Local fix branch from the pre-commit hook (`hooks/sg-fix-branch.sh`, full mode) | `test_fix_branch.py` with the real gate, guard and credits code, a fake scanner and a fake `kiro-cli`. It checks that a fix branch is made and that the working tree, index, HEAD and branch stay the same. It also checks that no branch is made after a disallowed edit, an edit to the real repository, or a shadowing agent. Not run with a real Kiro agent on a real repository yet. |
| `examples/consumer-full-loop.yml` (PR open, push, fix, report in one file) | Written, not run. |
| Kiro credits in job summaries and fix PRs (`scanner/kiro_credits.py`) | Unit tested, and the `stream-json` event format was checked against a real local `kiro-cli` run (0.03 credits for a one-word reply). Not yet seen on a GitHub run. |
| Playground: lightning strike on launch, Ledgerlight listed first, page scrolls to the top on a new route | `strike.test.ts`, type check and build pass. Not viewed in a browser here. |
| Deployed Worker | `/api/health` on 2026-11-29 reports `privateDemoAvailable` and `privateDemoFixEnabled` as true. |

## Gaps Found By The 2026-11-29 Run

- **MCP findings were never fixed by the fix jobs (fixed, PR #48).** The working copy renamed `mcp.json` so Kiro could not start the servers, and the Remediation agent may only write `**/mcp.json`. `scanner/mcp_park.py` now moves the configs out of the copy and puts them back before the fix gate, with no agent permission change.
- **Merged fix PRs change the intentionally vulnerable demos (by design).** Demo fix PRs merge into `main` to show the loop and are reverted by hand. While `demo/vulnerable-ai-app` is in its fixed state the demo-corpus property test fails; PR #66 restored it on 2026-12-03.

- **No post-merge learn PR (fixed; learn PRs #51 and #64 opened live).** After PR #18 merged, only `self-scan.yml` ran. `report-fix.yml` is `workflow_call` only, and this repository has no workflow on `pull_request: closed` that calls it. `examples/consumer-report-fix.yml` is a template and is not installed here. So no `evolution/reports/` PR was opened, and that is expected from the current code, not a failure of `report-fix.yml`. Closing the gap needs a `self-report-fix.yml` plus the `SG_APP_ID` and `SG_APP_PRIVATE_KEY` secrets and `SG_EVOLUTION_OPT_IN`.
- **Ledgerlight showed no remediation.** The deployed Worker now has the switch on (see above), so the likely cause is that the remediation toggle was not ticked (it was off by default then; it now starts ticked when the Worker allows it). The Worker sends `propose_fixes` only when `PRIVATE_DEMO_FIX_ENABLED` is exactly `"true"` in the deployed Worker and the visitor ticked the toggle. `wrangler.toml` has it `"true"`, but whether the deployed Worker has it, or the toggle was ticked, cannot be read from the repository. The private workflow itself declares the input and the `fixes` job is wired, so the skip came from the input being absent.

- **Haunted Storyteller opened no fix PR.** Run 46234555337 (launch `pg-033ddd9eae19`, 2026-11-29): every job succeeded and `Propose Fix (Draft PR)` was skipped, because the `propose-fix` input was false. The Worker's status for that launch records `proposeFix: false`, so the request never asked for a fix (the toggle was off, which is its default). Nothing failed. The Worker would have answered 429 had a fix launch hit a limit. The launch button now reads "Launch demo and propose a fix" when the toggle is on.

- **No HTML report after a demo.** The Pages site is rebuilt from one run's artifacts and replaces the previous site, so only the demo from the latest run has a `report.html` (on 2026-11-29 the site held only `crypt-keeper-mcp`; `haunted-storyteller/report.html` returned 404). The Results page linked to the site root as "Full HTML report". It now offers an "HTML report" download built in the browser from the results shown (all values escaped), and the site link is labelled "Results site (latest run only)". The Pages site still keeps only the latest run. The private Ledgerlight results show counts only and have no report.

Back to the [index](README.md).

## Example Targets For Scan By URL

The Playground offers two public, deliberately vulnerable multi-agent projects as one-click examples: `opena2a-org/damn-vulnerable-ai-agent` and `GenAI-Security-Project/finbot-ctf`. They are third-party projects, and clicking one only fills the form. The scanner reads `uv.lock` and `poetry.lock` (added so FinBot's dependencies are checked), covered by offline tests with a mocked OSV. Neither repository has been scanned live from the build environment, because it had no network access, so no results are claimed here.

## Future, Not Needed Now: Kiro Crew

Nothing in the loop depends on Kiro Crew. `learn-review.yml` does the Learn review in GitHub Actions today. A Crew
app could run the same review on a schedule and post digests. The code for it lives in its own repository:
https://github.com/Fabr1ce/supplaiguard-steward.

### What The Steward Repository Has

`SupplAIGuard Steward` is a Kiro Crew app in its own repository (`Fabr1ce/supplaiguard-steward`). It runs a copy of this scanner on local checkouts the user picks, on demand or on a paused weekly schedule, keeps a history per repository, and reports new, resolved and returning findings. Its agent is read-only and may run only the steward script. Verified: the script, 13 unit tests and `kiro-cli agent validate`. Not verified: installing and running it inside Kiro Crew, which was not available in the build environment.
