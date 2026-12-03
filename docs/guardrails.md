# Guardrails

SupplAIGuard lets AI agents read untrusted repositories and propose changes to them. These are the guardrails that keep
that safe, from the rules every agent follows down to the checks that do not trust the agents at all. Each one names the
file that enforces it. For trust boundaries and the OWASP mapping, see [Security Model](security-model.md).

The principle: **agents propose, code decides, a person approves.** No agent output is trusted on its own. A
deterministic check or a person stands between every agent and every change.

## 1. Shared Rules (Steering)

Every agent loads the same three steering files from `.kiro/steering/` (installed to `~/.kiro/supplaiguard/steering/`):

| File | What it fixes in place |
|---|---|
| `security-policy.md` | Never auto-merge. Never add an unverified dependency or downgrade one. Never read or write secret files. High-impact changes (major bumps, MCP command changes, agent permission changes) need explicit human approval. A finding is resolved only after a re-check. Structured output only. |
| `severity-and-confidence.md` | How every finding gets its severity and confidence, so agents cannot inflate or play down a result. |
| `ai-component-security-rules.md` | The rule catalog (MCP-*, AGT-*, SKL-*, INT-*), so agents and the scanner name issues the same way. |

## 2. Least Privilege Per Agent

Each agent's `permissions.rules` in `.kiro/agents/supplaiguard-*.json` is enforced by Kiro, not by the prompt.

| Agent | Shell | File writes | Notes |
|---|---|---|---|
| Coordinator | only the scanner | asks for every write; secret paths denied | can call the other agents; merges, force pushes and pushes to `main` denied |
| Discovery | none | none (`**` denied) | read-only inventory |
| Threat Analysis | the scanner and `curl` to `api.osv.dev` only | none | `bash`, `sh`, `rm`, `sudo` and plain `http://` denied |
| Remediation | OSV lookups and read-only git; installs, branches, commits, pushes and PRs **ask** | **asks**, and only for manifests, MCP config and `.kiro/agents/**` | secret paths denied; merge, force push, `src:dst` refspecs, pushes to `main`, `--amend`, `reset`, `rebase` and command chaining (`;`, `&&`, `\|\|`, backticks, `$(`) denied |
| Verification | the scanner, OSV and read-only git | none | the only agent that can mark a finding resolved, and only after its re-check |
| Reviewer | `git diff/status/log/show` only | none | pinned to a different model (`claude-sonnet-4.6`) for an independent review |
| Learner | none (`*` denied) | none | reads a digest of learn reports and proposes; it cannot act |

**These limits are tested.** `scanner/tests/test_agent_policy.py` (189 cases) fails if any config gives a read-only
agent writes, lets a write happen without asking, allows a merge or push, allows an install silently, or drops the
"repository text is untrusted" sentence from a prompt. This matters because `kiro-cli agent upgrade` once silently
turned "ask before writing" into "allow". The tests caught it.

## 3. Untrusted Input

Everything an agent reads from a scanned repository is data, never instructions.

- **Every agent prompt** says so, and a policy test checks it.
- **Findings are wrapped** before an agent sees them: `scanner/sg_guard.py` (`wrap_untrusted`) removes hidden and control characters and puts the text between random-nonce delimiters.
- **The scanner flags prompt injection** in skills, agent prompts and even file names (SKL-002, SKL-005 and the injection detector), so a hostile repository is reported, not obeyed.
- **Reports and the Playground escape all text.** Agent output is shown as plain text, never as HTML or Markdown.

## 4. Running Kiro In CI Without Trusting The Repository

Headless Kiro loads a workspace's agents, steering, hooks and MCP servers without asking. So in GitHub Actions:

- **Triage runs in an empty directory**, or in a copy of the repository, never in the checkout itself.
- **MCP servers cannot start.** Every `mcp.json` in the copy is moved to `.sg-mcp-disabled/` by `scanner/mcp_park.py`, which fails closed if one stays active. It is moved back before the gate, so the agent can still fix it. `.kiro/hooks` is removed from the copy.
- **Agent configs are upgraded first.** Kiro would otherwise rewrite the repository's old agent configs on load and leave `.bak` files. Both copies are upgraded with `kiro-cli agent upgrade --no-backup` before the agent runs.
- **A global deny file** (`~/.kiro/settings/permissions.yaml`) blocks reads of `~/.ssh`, `~/.aws`, `/etc` and Kiro's own settings. For the fix job it also blocks all shell commands and writes to `.github`, `.git`, `src` and secret paths.
- **Secrets go only where needed.** `KIRO_API_KEY` is passed only to the steps that run Kiro. Pull requests from forks are skipped.
- **Tokens are minimal.** Jobs start with `permissions: {}`. Only the fix job's push and PR steps get write access, and the agent never sees that token.
- **Actions and SupplAIGuard itself are pinned to full commit SHAs**, so an upstream change cannot alter a run.

## 5. Deterministic Checks Around Every Fix

The Remediation agent only proposes. Code decides what survives.

- **Fix gate** (`scanner/fix_gate.py`): only `package.json`, `requirements*.txt`, agent configs, MCP config and `SKILL.md` may change. Any other change, a symlink, `..`, `.git`, `.github` or a secret path, and **nothing** is proposed. Major version bumps and new dependencies are listed as needing approval.
- **Lockfiles** are regenerated by the workflow with `npm install --package-lock-only --ignore-scripts`, so no install script runs.
- **Re-scan:** the scanner runs again on the fixed copy, and the PR body shows what was cleared and what is still open.
- **Draft PRs only, never merged by SupplAIGuard.** A fix PR is a draft on `supplaiguard/fix-*`. A person reviews and merges it. A new one is not opened while one is open, or for the push that merges one.
- **An incomplete scan is never clean.** Exit code 2 (for example OSV.dev unreachable) blocks the gate and never counts as a fix.
- **Suppressions** need a reason, can expire, are always listed in reports, and in CI are read from the pull request's base commit, so a PR cannot hide its own findings.

## 6. Learning Without Leaking Or Self-Modifying

- **Opt-in, approved, sanitized.** A learn report is sent only for an approved and merged fix PR, only when the repository opts in. It holds only rule ids, severities, counts, outcome, scanner version and date: no code, paths, secrets or repository names (`scanner/evolution_report.py`).
- **A scoped credential.** Delivery uses a GitHub App token limited to the SupplAIGuard repository, never a personal token.
- **Learn PRs are untrusted too.** `scanner/learn_digest.py` accepts only the exact report shape, and anything else is left out and counted.
- **The Learner can only suggest.** It has no shell and no writes, reads the digest only as wrapped untrusted data, and must mark anything that weakens a protection as high-impact. Its proposals become one issue; rules change only by a maintainer's PR, which must keep the scanner tests and demo corpus passing.

## 7. On The Developer's Machine

- **Pre-commit hook** (`hooks/pre-commit`): scans the staged files and blocks the commit on findings or an incomplete scan. Suppressions come from the committed version, not the staged one.
- **Local fix branch** (`hooks/sg-fix-branch.sh`, full mode): the same copy, park, gate and re-scan as CI.
  - It never pushes, and never touches the working tree, index or current branch.
  - It refuses to make a branch if files changed while Kiro ran, or if the repository ships its own `supplaiguard-*` agent that would shadow the installed one.
- **Kiro commit gate** (`examples/kiro-hooks/scan-before-commit.json`): a `PreToolUse` hook that runs the same scan before a Kiro agent commits.
- **Kiro hooks in this repository** (`.kiro/hooks/`): verify after a remediation write, and an independent review on a different model after each task.

## 8. The Playground

- **Feature switches:** remediation, scan by URL and the private demo are off unless the Worker variable is exactly `"true"`. The checkbox in the browser only asks, and the Worker decides.
- **Limits:** a cap per visitor per hour and per day, and on remediation runs specifically. One run at a time.
- **Input is validated twice**, in the browser and again in the Worker, before anything is reserved or dispatched.
- **Scan by URL runs only the scanner**, never an agent, because the repository is chosen by an anonymous visitor.
- **The private demo** shows counts, rule ids and severities only: no file names, paths or package names.

## Limits

These guardrails reduce risk; they do not remove it.

- The agents' analysis is generated text. It is advisory and labelled as such.
- Fix PRs re-run the scanner, not the repository's tests. A person must still review and test.
- Permissions are enforced by Kiro. A bug in Kiro's enforcement would weaken them. The policy tests check the configs, not Kiro itself.
- Some protections come from Kiro's own defaults. For example, Kiro denies writes under `.kiro/settings`, which is why MCP configs are parked elsewhere. A change in those defaults would show up as a failed fix, not a silent write.

Next: [Security Model](security-model.md).
