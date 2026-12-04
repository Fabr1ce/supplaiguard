<p align="center">
  <img src="assets/banner-rounded.gif" alt="Animated SupplAIGuard banner: a stitched green and purple Frankenstein ghost-shield inside a five-step loop: Discover, Analyze, Remediate, Verify, Learn, then back to Discover" width="760">
</p>

# SupplAIGuard

**Kiro-powered autonomous security for AI-native applications.**
*Prevent locally. Detect continuously. Remediate intelligently. Verify automatically.*

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2ea44f?style=for-the-badge"></a>
  <img alt="Kiroween 2026: Frankenstein" src="https://img.shields.io/badge/Kiroween%202026-Frankenstein-ff7518?style=for-the-badge">
  <img alt="Built with Kiro" src="https://img.shields.io/badge/built%20with-Kiro-8e44ff?style=for-the-badge">
</p>
<p align="center">
  <img alt="Kiro CLI v3" src="https://img.shields.io/badge/Kiro%20CLI-v3-8e44ff?style=flat-square">
  <img alt="Custom agents: 7" src="https://img.shields.io/badge/custom%20agents-7-blueviolet?style=flat-square">
  <img alt="Python 3.15" src="https://img.shields.io/badge/python-3.15-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Vulnerability data: OSV.dev" src="https://img.shields.io/badge/vuln%20data-OSV.dev-4285F4?style=flat-square&logo=google&logoColor=white">
  <img alt="Property-based tests: Hypothesis" src="https://img.shields.io/badge/tests-property--based%20(Hypothesis)-3f8f3f?style=flat-square">
  <img alt="Scanner dependencies: none" src="https://img.shields.io/badge/scanner%20deps-none%20(stdlib)-lightgrey?style=flat-square">
  <a href="https://github.com/Fabr1ce/supplaiguard/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Fabr1ce/supplaiguard?style=flat-square"></a>
  <a href="https://github.com/Fabr1ce/supplaiguard/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Fabr1ce/supplaiguard?style=flat-square&logo=github"></a>
</p>

SupplAIGuard protects the software supply chain of AI applications. Beyond
traditional dependency scanners, it analyzes AI-specific components such as MCP server
configurations, agent definitions, and agent tool permissions that
deterministic tools miss.

**Try it:** the [Playground](https://fabr1ce.github.io/supplaiguard/playground/) launches a real scan, Kiro triage and
an optional Kiro fix on the demo projects, and shows the attack paths between agents, tools, MCP servers and
dependencies. No login needed.

<p align="center">
  <img src="assets/attack_path.png" width="760" alt="Playground attack paths graph for a demo run. Four columns: entry point, agent, tool or MCP server or dependency, and what it allows. Repository content and the ghostwriter skill instructions lead to the ghostwriter Kiro agent, which reaches a shell with no command allow-list, file writes to any path, and the crypt-keeper and ghost-feed MCP servers. Those lead to impacts such as running any command, rewriting code and configs, overridden instructions, exposed secrets, tools running unprompted, running code from the web and data sent outside. The application code ships jinja2 3.1.2, which leads to a known CVE, fixed in 3.1.6. Paths Kiro's analysis named are in purple.">
</p>
<p align="center"><sub>Attack paths in the Playground: what an attacker controls, which agent acts on it, what that agent can reach, and what that allows. Paths in purple are the ones Kiro's analysis named.</sub></p>

**The whole loop runs end to end.** A pre-commit hook blocks risky commits on your machine. GitHub Actions scans and
triages every pull request and push. On findings, Kiro proposes a fix as a draft pull request. A person approves and
merges it, a sanitized learn report comes back to this repository, and the Learner agent reviews every report and
proposes rule changes as an issue. Live evidence, with run ids: [End to end, live](#end-to-end-live).

## Why AI agents (and not just another scanner)?

Traditional supply-chain tools (Dependabot, `npm audit`, Snyk, GHAS) are deterministic and
excellent at what they do: match a package version against an advisory. But each works in
its own silo: one looks at dependencies, another at code, none read your MCP config or
your agent definitions, and none connect what they find.

AI-native apps break that model, because the risk is in the *combination*:

- an agent with `tools: ["*"]` (AGT-001) **and** an MCP server that auto-approves every
  tool (MCP-001) **and** an instruction to ignore safety rules (SKL-002) is an attack path,
  not three unrelated warnings;
- a vulnerable dependency matters more when an over-privileged agent can reach it.

SupplAIGuard is deliberately **hybrid**:

| Job | Done by | Why |
|---|---|---|
| Exact checks: CVE lookups, MCP/agent rule matches | Deterministic scanner (`scanner/sg_scan.py`) | Reproducible, testable, no hallucination, same result locally and in CI |
| Connect findings across files, judge intent (SKL-*), triage, explain | Agents | Needs context and reasoning across silos |
| Take action: propose a fix, apply it with approval, re-check it | Agents + human approval | Closes the loop instead of just reporting |
| Prove it worked | Scanner re-run by the Verification agent | A file edit is never treated as "resolved" |

The agents never replace the deterministic checks; they sit on top of them, connect the
dots, and act, within hard limits (read-only roles, scoped writes, no auto-merge).

### Why Kiro

SupplAIGuard is built *with* Kiro and *on* Kiro, and each Kiro feature maps to a job here:

| Kiro feature | How SupplAIGuard uses it |
|---|---|
| **Specs** | The whole project is spec-first: `requirements.md` → `design.md` → `tasks.md` in `.kiro/specs/supplaiguard/`, with every task traced to a requirement |
| **Steering** | The security policy, scoring rules and rule catalog are shared steering that every agent follows (`.kiro/steering/`) |
| **Custom agents** | Seven narrowly scoped agents with different permissions (`.kiro/agents/`) |
| **Skills** | Reusable procedures such as OSV lookup and verification (`.kiro/skills/`) |
| **Hooks** | Analyze on manifest change, verify after a write, and an independent review on a different model after each task (`.kiro/hooks/`) |
| **MCP** | The demo MCP server and the MCP configs the tool audits |
| **Kiro CLI headless** | Runs in GitHub Actions for triage, the fix PR (`remediate.yml`, `demo-triage.yml`) and the Learn review (`learn-review.yml`) |
| **Kiro Crew** | Future, and not needed for the loop to work: the SupplAIGuard Steward, a Kiro Crew app in its own repository (https://github.com/Fabr1ce/supplaiguard-steward) |

Kiro Powers aren't used yet. This is our reading of why the pieces fit together, not a
benchmark against other coding agents.

## How it works

Every run is the same loop: **Discover, Analyze, Remediate, Verify, Learn**. The deterministic scanner
does the exact checks, Kiro agents do the reasoning and the fixing, and you decide what changes.

<p align="center">
  <img src="assets/e2e-flow.svg" width="100%" alt="End to end flow. 1, on the developer machine: git commit, the pre-commit hook scans the staged files; a clean scan lets the commit go ahead, findings block it and, in full mode, Kiro writes a fix on a new local branch that the developer reviews before pushing. 2, in GitHub Actions: a pull request or push is scanned and triaged by Kiro; findings on main lead Kiro to fix a copy and open a draft fix pull request; a person approves and merges it; report-fix scans before and after and opens a sanitized learn pull request. The Playground starts the same scan, triage and optional fix on demo projects through a Cloudflare Worker.">
</p>

```mermaid
flowchart LR
    you(["You run the coordinator"])
    save(["You save a manifest<br/>or agent config"])

    d["1 Discover<br/>Discovery agent"]
    a["2 Analyze<br/>Threat Analysis agent"]
    ok{{"YOU approve<br/>every file write"}}
    r["3 Remediate<br/>Remediation agent"]
    v["4 Verify<br/>Verification agent<br/>PASS, FAIL or NEEDS_REVIEW"]
    l["5 Learn<br/>local history<br/>learn PR + Learner agent review"]
    scan[["Deterministic scanner<br/>rules + OSV.dev"]]
    rev["Reviewer agent<br/>different model, read-only"]

    you --> d
    save -.->|"hook: analyze on save"| d
    d --> a
    a --> ok
    ok -->|"approved"| r
    r -->|"hook: verify after a write"| v
    v --> l
    l -.->|"back to Discover"| d
    a --- scan
    v --- scan
    v -.->|"hook: task finished"| rev

    classDef human fill:#ffe9a8,stroke:#d49a00,color:#222,stroke-width:2px
    classDef planned fill:#f1f1f1,stroke:#999,color:#444,stroke-dasharray:5 4
    classDef core fill:#dff5e1,stroke:#3a9d4f,color:#222
    classDef agent fill:#fff,stroke:#333,color:#222
    class ok human
    class scan core
    class d,a,r,v,rev agent
```

<sub>Yellow is a human decision. Green is deterministic code. Dotted arrows are hooks (labelled with what fires them) and the Learn loop back to Discover.</sub>

### Where each Kiro feature is used

| Kiro feature | Where | What it does here |
|---|---|---|
| **Custom agents** | `.kiro/agents/` | Seven agents, each with its own permissions: coordinator, discovery, threat analysis, remediation, verification, a reviewer that runs on a different model, and the learner. Only the coordinator and remediation can write, and both ask first. |
| **Skills** | `.kiro/skills/` | The procedures the agents follow: `sg-npm-inventory` (Discover), `sg-osv-dependency-scan` and `sg-ai-component-rules` (Analyze), `sg-remediation` (Remediate), `sg-verification` (Verify), `sg-findings-schema` (the shared output format). |
| **Steering** | `.kiro/steering/` | Always-on rules every agent follows: the security policy, severity and confidence scoring, and the rule catalog. |
| **Hooks** | `.kiro/hooks/` | Analyze when a manifest or agent config is saved; verify after a write; have the reviewer agent check each finished task. |
| **Headless CLI** | CI | Triage of the findings with read-only tools, and the Remediation agent's fix on a copy of the repository, opened as a draft PR. |
| **Learner agent** | CI | After a learn PR merges, a read-only agent reviews every merged report and proposes rule or fixture changes as an issue. |
| **Kiro GitHub app, Kiro Crew** | future, not needed | The app could address review comments on fix PRs. The Crew steward (`Fabr1ce/supplaiguard-steward`) would run the Learn review on a schedule; `learn-review.yml` does it today. |

### Where you stay in control

1. **Every file write asks you first.** The Remediation agent can only edit manifests and agent or MCP config, each edit prompts you, and secret files are denied outright. Dependency installs prompt too, because install scripts run code.
2. **High-impact changes need your explicit approval:** major version bumps, MCP command changes and permission changes.
3. **Nothing is "resolved" because a file changed.** A finding is resolved only when the Verification agent's re-scan no longer reports it.
4. **Fixes land on their own branch, and nothing merges itself.** The Remediation agent first checks your working tree is clean, then works on a new `supplaiguard/fix-<scan_id>` branch, commits only the files it changed, and asks before pushing that branch and before opening a pull request. Its report starts with the branch, commit and PR link. Merging, force-pushing and pushing any other branch are denied outright.
5. **A failed scan is never a clean scan.** If anything cannot be checked, the result is INCOMPLETE (exit code 2).

### End to end, live

Each step below ran on GitHub with real Kiro agents, and a person made every merge.

| Step | Live evidence |
|---|---|
| Scan, Kiro triage and a draft fix PR | Demo triage run 47143540952 (`haunted-storyteller`) opened fix PR #63. Earlier: run 47040734661 opened PR #50, run 46225597911 opened PR #18. |
| A person approves and merges | PR #63 approved and merged 2026-12-03 15:58 UTC. |
| Sanitized learn report | `report-fix.yml` opened learn PR #64 (`evolution/report-47145052375-1`), merged 16:02 UTC. |
| Learner agent review | `learn-review.yml` run 47145836437 read all 3 merged reports and opened issue #65: PROPOSE CHANGES, adding regression fixtures for AGT-001, AGT-004, SKL-002, SKL-004 and SKL-005. |
| Fix from a repository's own push | Private Ledgerlight demo: `remediate.yml` run 47030245464 opened draft PR #1 there, outcome `fixed`, 0.71 Kiro credits. |
| Scan a public repository by URL | Playground run 46227040305 scanned `opena2a-org/damn-vulnerable-ai-agent`. |
| Pre-commit hook and Windows | `windows.yml` run 46807814441: scanner tests, installer and the hook blocking a risky commit under Git for Windows. |

Test suites today: 921 scanner tests, 367 Playground tests and 285 Worker tests, all passing. What each piece was
checked with, and what still has limits: [Status](docs/status.md).

## Guardrails

Agents read untrusted repositories and propose changes, so every layer assumes the agent can be wrong or manipulated.
**Agents propose, code decides, a person approves.** In short:

| Layer | Guardrail |
|---|---|
| Rules | One security policy, scoring and rule catalog in `.kiro/steering/` that every agent follows: never auto-merge, never touch secrets, high-impact changes need approval, nothing is resolved without a re-check. |
| Agents | Least privilege enforced by Kiro, not by prompts. Five of seven agents cannot write. The Coordinator and the Remediation agent ask before every write, and the Remediation agent is limited to manifests and config. Shell commands are allow-listed, and merges, force pushes and command chaining are denied. 189 policy tests keep it that way. |
| Untrusted input | Findings reach agents only wrapped by `sg_guard.wrap_untrusted`. Every prompt says repository text is data, never instructions. The scanner flags prompt injection. |
| CI | Kiro runs in an empty directory or a copy, with MCP servers parked so they cannot start, hooks removed, and a global deny file. Tokens are minimal, the API key goes only to Kiro steps, and everything is pinned to commit SHAs. |
| Fixes | A deterministic fix gate decides what may change, the scanner re-checks the result, and fix PRs are drafts a person merges. An incomplete scan is never clean. |
| Learning | Sanitized, opt-in reports through a scoped GitHub App. The Learner agent has no shell or writes and can only open an issue. |
| Local | A pre-commit hook blocks risky commits. The local fix branch never pushes and never touches your working tree. |
| Playground | Features are off unless switched on in the Worker, with limits per visitor. URL scans never run an agent. The private demo shows counts only. |

Each guardrail, the file that enforces it, and its limits: [Guardrails](docs/guardrails.md).

## Documentation

The [docs](docs/README.md) folder explains how the pieces fit together:

- [Architecture](docs/architecture.md): components, trust boundaries and data flow.
- [Flow](docs/flow.md): an end to end walkthrough from a local scan to a merged fix.
- [Guardrails](docs/guardrails.md): every guardrail on Kiro and the agents, where it is enforced, and its limits.
- [Security Model](docs/security-model.md): untrusted inputs, OWASP agentic mapping, permissions per workflow.
- [Operations](docs/operations.md): setup checklist, how to run each workflow, troubleshooting.
- [Status](docs/status.md): what is tested, what has never run live, and what is planned.

## Quick start

**You need:** [Kiro CLI](https://kiro.dev/docs/cli/setup/) v3 (signed in), Python (3.15, the
latest stable, is recommended and pinned in `.python-version`; the scanner is standard-library
only and was also run on 3.10), and internet access to `api.osv.dev` (the only external call). The TypeScript MCP demo needs Node 22 or newer (`.nvmrc` pins 26, the current LTS).

```bash
git clone https://github.com/Fabr1ce/supplaiguard.git
cd supplaiguard
```

**1. Scan the bundled demo (no Kiro or API key needed).** The deterministic scanner
uses only the Python standard library:

```bash
python3 scanner/sg_scan.py demo/vulnerable-ai-app
echo "exit code: $?"      # 0 clean | 1 findings | 2 scan errors (never a false all-clear)
```

Expected: 8 findings and exit code `1`: a vulnerable `lodash@4.17.4`, plus MCP-001/003/005,
AGT-001/004 and SKL-002/005 from the seeded insecure configs. Point it at any repo:
`python3 scanner/sg_scan.py /path/to/your/repo`. Add `--offline` to skip OSV (reported as
an error, not as clean).

In a terminal this prints a short report: PASS, FAIL or INCOMPLETE, the count by severity, then
each finding with its fix. When the output is piped or read by an agent it is JSON, as before.

Useful flags:
- `--format auto|text|json|md|html` picks what is printed. `auto` (the default) is `text` in a terminal and `json` otherwise; `--pretty` indents the JSON. Colour is off when `NO_COLOR` is set.
- `--format md|html` prints a Markdown summary or a self-contained HTML report **to the terminal**; it does not save a file. To save it: `python3 scanner/sg_scan.py <repo> --format html > report.html`.
- `--out-dir DIR` **saves** `findings.json`, `summary.md` and `report.html` into `DIR` (and still prints the JSON).
- `--fail-on high` makes the exit code 1 only for findings at or above that severity.
- `--environment local|ci` labels the scan; it defaults to `ci` when `GITHUB_ACTIONS=true`.
- `--history [FILE]` appends a record of this scan to the Learn history (default `.supplaiguard/history.jsonl` in the scanned repo); `--learn-report` summarises it. See [Learn](#learn-what-it-does-today).
- `--suppressions FILE` applies reviewed false positives: each needs a reason, a rule plus a file, and can expire; suppressed findings are still listed in every report, and a broken file exits 2.

Run the property-based tests (Hypothesis; the scanner itself needs no dependencies):

```bash
uv venv --python 3.15 scanner/.venv
uv pip install --python scanner/.venv/bin/python -r scanner/requirements-dev.txt
scanner/.venv/bin/python -m pytest scanner/tests -q
```

**2. Run the agents from any repository.** Install them globally once:

```bash
./install.sh --dry-run    # preview what gets copied to ~/.kiro
./install.sh              # agents -> ~/.kiro/agents, policies/skills -> ~/.kiro/supplaiguard
```

Then, in the repo you want to check:

```bash
cd /path/to/your/repo
kiro-cli chat --agent supplaiguard-coordinator "Run a full SupplAIGuard scan."
```

The coordinator runs discover → analyze → remediate → verify. It asks before writing any
file, and a finding counts as resolved only after verification re-checks it.

Re-run `./install.sh` after editing anything under `.kiro/`. Remove everything with
`./install.sh --uninstall`.

**On Windows** (PowerShell 5.1 or 7, with [Git for Windows](https://git-scm.com/download/win) and Python 3), install
Kiro CLI with `irm 'https://cli.kiro.dev/install.ps1' | iex`, then:

```powershell
.\install.ps1 -DryRun      # preview
.\install.ps1              # same layout as install.sh, under %USERPROFILE%\.kiro
.\install.ps1 -GitHook C:\src\my-repo [-FullScan]   # optional pre-commit hook
.\install.ps1 -Uninstall
```

If PowerShell refuses to run the script, allow it for this session only:
`Set-ExecutionPolicy -Scope Process Bypass`. The pre-commit hook is a bash script that Git for Windows runs with its own
bash, so no WSL is needed. The `windows.yml` workflow runs the scanner tests, the installer and the hook on a Windows
runner. Not checked there: a real `kiro-cli` on Windows, because the runner has no Kiro login. The agents' shell rules
allow the scanner only as `python3 ...`, and on Windows `python3` is often a Microsoft Store stub. The installer warns
when that is the case.

## Run it in CI (GitHub Actions)

Any repository can call the shared, reusable workflow. Copy `examples/consumer-workflow.yml`, and pin
**both** the `uses:` line and `sg-ref` to the same full commit SHA (branches and tags are rejected on
purpose: a tool that flags unpinned remote dependencies must not be one).

```yaml
jobs:
  supplaiguard:
    permissions:
      contents: read
    uses: Fabr1ce/supplaiguard/.github/workflows/scan.yml@<FULL_COMMIT_SHA>
    with:
      sg-ref: <FULL_COMMIT_SHA>
      fail-on: high
```

- **No secrets needed.** The deterministic scan never runs code from the repository it scans.
- **Gate:** exit 1 means findings at or above `fail-on`; exit 2 means the scan could not finish, which
  is never treated as clean. Results go to the job summary and a downloadable HTML report.
- **Suppressions** come from the pull request's *base* commit, so a PR cannot hide its own findings.
- **Dependabot PRs** are scanned like any other PR, so the result describes the dependencies after the update.
- **Agent triage** (Kiro CLI headless, input `agent-triage`, needs `KIRO_API_KEY`) is off by default in `scan.yml`.
  It runs in an empty directory with read-only tools, because headless Kiro loads the workspace's agents,
  steering and MCP config without a trust prompt.
- This repository scans its own `.kiro/` with the same workflow (`.github/workflows/self-scan.yml`).
- **Headless triage inside the demo folders (manual).** *Actions > Demo triage > Run workflow* runs the threat-analysis agent
  in a copy of `vulnerable-ai-app`, `haunted-storyteller`, `crypt-keeper-mcp` or `seance-gateway` (or all of them), so
  the agent sees a realistic repository. It needs the `KIRO_API_KEY` secret. Every MCP config in the copy is parked
  outside it by `scanner/mcp_park.py`, because headless Kiro starts workspace MCP servers without a prompt and the demos
  contain insecure ones (an unpinned `npx` package with `autoApprove: *`). The parked configs are put back before the fix
  gate, so MCP findings can be fixed too, and the scanner runs on the untouched original. Read-only tools, no shell, output printed in the job log and uploaded as an artifact.
  **Optional `propose-fix` input (ran live and opened fix PRs #18, #50 and #63):** a separate job lets the Remediation
  agent edit a copy of the demo and opens a **draft pull request** for a person to review. The agent only proposes.
  `scanner/fix_gate.py` decides what may change, with no model involved: only `package.json`, `requirements*.txt`,
  agent and skill files and MCP config (never source, secrets, workflows or `.git`, and no symlinks). The lockfile is
  regenerated with `npm install --package-lock-only --ignore-scripts`, so no install script runs. The scanner re-runs
  and its before and after result goes in the PR body, together with a warning for any major version change or new
  dependency, which need your explicit approval. The tests are not run and nothing is marked resolved: that stays with
  the Verification agent. The triage job keeps `contents: read`; only this job can write. Needs `KIRO_API_KEY` and
  *Settings > Actions > General > Allow GitHub Actions to create and approve pull requests*. Because a `GITHUB_TOKEN` PR
  does not start other workflows, close and reopen the draft to run the scan checks on it.
  The Playground can request this job through the Worker setting `PROPOSE_FIX_ENABLED` (off unless exactly `"true"`; when on, the Playground checkbox starts ticked); see
  `playground/README.md` for the flow, the limits, the cost and how to turn it off.
  The Playground can also scan a public GitHub repository by URL through the Worker setting `SCAN_URL_ENABLED` (off unless exactly
  `"true"`; scanner only, no agent). It dispatches `scan-repo.yml` with validated inputs. URL scans are deterministic only (no agent runs on a scanned repository).
  It ran live by manual dispatch (run 45071479996) and from the Playground (run 46227040305). See "Scan By URL Flag" in `playground/README.md`.
  The same run publishes the results to **GitHub Pages** (the site root is a homepage that leads to the Playground and shows the latest run lower down), so nobody needs a GitHub login or Actions access to read
  them: a page per demo with the scanner's HTML report and the agent's triage text (escaped, shown as plain text; a
  skipped or failed triage is stated on the page). The run page also shows the findings table in its job summary.
  The same publish step deploys the Playground. One-time setup: *Settings > Pages > Source: GitHub Actions*, then run the workflow.

**Live results (for judges, no login):** https://fabr1ce.github.io/supplaiguard/ (appears after the first run of the
*Demo triage* workflow; before that it returns 404).
- **Fix a repository from its own push (opt-in).** The reusable `remediate.yml` scans the calling repository, lets the
  Remediation agent edit a copy, checks the edit with `scanner/fix_gate.py`, re-scans the result and opens a **draft** PR on
  `supplaiguard/fix-<run id>`. It skips while a fix PR is open and for the push that merges one; major bumps need `allow-major`.
  Setup is in `examples/consumer-remediate.yml` and the full sequence is in [Operations](docs/operations.md). Runs live in
  the private Ledgerlight demo (run 47030245464 opened its fix PR #1).
- **Report a merged fix (opt-in).** When a fix PR (`supplaiguard/fix-*`) is approved and merged, the reusable
  `report-fix.yml` scans the repository before and after the merge and opens a PR on this repository with one
  sanitized JSON file under `evolution/reports/`: rule ids, severities, counts, outcome, scanner version and date.
  It never includes source, config excerpts, secrets, paths, component names or your repository name. A fix counts
  only if the scan after the merge was complete. It uses a GitHub App token limited to this repository, and a
  maintainer reviews the PR; nothing auto-merges. Setup is in `examples/consumer-report-fix.yml`.
- **Learn from merged reports.** When a learn PR merges, `learn-review.yml` totals every merged report
  (`scanner/learn_digest.py`) and the read-only `supplaiguard-learner` agent proposes changes per rule. It can propose a
  regression fixture from a single report, when a rule fixed in a real repository has no case in the demo corpus.
  Proposals become one issue for a maintainer; nothing edits rules or merges by itself.
  Ran live end to end twice on 2026-12-03. First: fix PR #50, learn PR #51, and `learn-review.yml` run 47042116590,
  where the Learner decided NO CHANGE on too little data. Then: fix PR #63, learn PR #64, and run 47145836437, where the
  Learner proposed regression fixtures for five rules in issue #65.

```mermaid
flowchart LR
    pr(["Pull request or<br/>Dependabot update"])
    wf["Reusable workflow scan.yml<br/>pinned to a full commit SHA"]

    subgraph ci["GitHub Actions"]
        sc["Deterministic scanner<br/>no secrets, never runs repo code<br/>suppressions read from the base commit"]
        gate{"Gate<br/>0 pass, 1 findings,<br/>2 scan incomplete"}
        tri["Agent triage<br/>Kiro CLI headless in an empty directory<br/>read-only tools, deny rules"]
        fix["Kiro fix PR, draft, on its own branch<br/>fix gate + re-scan before it opens"]
        evo["Sanitized learn PR of a merged fix<br/>rule ids, counts, outcomes only<br/>opt-in report-fix.yml"]
    end

    sum(["Job summary and HTML report"])
    human{{"A human reviews and merges<br/>nothing auto-merges<br/>Kiro GitHub app can fix review comments, planned"}}
    maint{{"Learner agent reviews every report<br/>proposes changes as an issue<br/>maintainer decides"}}
    rules["Better rules and skills<br/>shipped as a new pinned SHA"]

    pr --> wf --> sc --> gate
    sc -.-> tri
    gate --> sum
    gate -->|"fix available"| fix --> human
    gate -->|"opt-in"| evo --> maint --> rules
    rules -.->|"consumers choose when to bump the pin"| wf

    classDef human fill:#ffe9a8,stroke:#d49a00,color:#222,stroke-width:2px
    classDef planned fill:#f1f1f1,stroke:#999,color:#444,stroke-dasharray:5 4
    classDef core fill:#dff5e1,stroke:#3a9d4f,color:#222
    classDef exp fill:#ffe8d6,stroke:#e07b39,color:#222,stroke-dasharray:5 4
    class human,maint human
    class rules planned
    class sc,gate,wf core
```

## Scan any public GitHub repo

```bash
python scanner/sg_scan.py --github owner/name                 # or https://github.com/owner/name
python scanner/sg_scan.py --github owner/name --ref v1.2.0    # a branch or tag
python scanner/sg_scan.py --github owner/name --out-dir out   # also write findings.json, summary.md, report.html
```

Or in GitHub Actions: **Actions > Scan a public GitHub repo > Run workflow**, with inputs `repo` and `ref`
(`.github/workflows/scan-repo.yml`). The report is the job summary plus the `supplaiguard-report` artifact.
The output names the target as `github.com/owner/name@<commit7>` and `findings.json` gets a `source` object
(`type`, `url`, `ref`, `commit`).

**Limits and defaults.** Shallow clone of one branch (`--depth 1`, no tags, no submodules), 120 s timeout,
200 MB size limit, at most 50,000 files, files over 5 MB skipped, symlinks that leave the clone are not
followed. Hitting any limit is reported as a scan error, so a truncated scan is never shown as clean.
Exit codes: 0 clean, 1 findings, 2 invalid input or scan error (fetch failures included).
**Not supported:** private repositories (no tokens are used), hosts other than github.com, scanning by commit SHA.

**Security model (OWASP Top 10 for Agentic Applications, 2026).** The repository you scan is hostile input.

| Risk | Control |
|---|---|
| ASI01 Agent Goal Hijack | Strict input validation (`scanner/sg_guard.py`: allow-list, no instruction-like text, no hidden characters). A prompt-injection detector flags override text in README, SKILL.md, agent and MCP files, file names and the HEAD commit message as `suspicious_agent_skill`. Repo text reaches an agent only wrapped by `wrap_untrusted`. |
| ASI02 Tool Misuse | `git` runs from an argument list with no shell, a rebuilt URL and a validated ref. |
| ASI03 Identity and Privilege Abuse | No tokens, isolated `HOME`, empty git config, `contents: read` only. |
| ASI04 Supply Chain | github.com over https only, no submodules, scanner is standard library only, only package names and versions go to OSV.dev. |
| ASI05 Unexpected Code Execution | Nothing from the repository is installed, built or run. Git hooks are disabled. |
| ASI06 Memory and Context Poisoning | No state is written from repo text. Evidence is sanitized and truncated. |
| ASI07 Inter-Agent Communication | Not applicable to the CLI. The triage hand-off is structured and wrapped. |
| ASI08 Cascading Failures | Timeouts, size limits, per-collector isolation. Any failure is an error, never a clean result. |
| ASI09 Human Trust Exploitation | Reports escape repo text (HTML, Markdown, terminal). An injection finding is never shown as clean. |
| ASI10 Rogue Agents | Not applicable. No agent is started, and the feature is read-only. |

Details and the test for each control: `.kiro/specs/scan-github-repo/design.md`.

## Built from Kiro primitives

The agent side is built **from Kiro primitives**; the only code is the deterministic scanner, the workflows and the Playground:

- **Agents** (`.kiro/agents/*.json`): a Coordinator plus Discovery, Threat
  Analysis, Remediation, Verification, an independent Reviewer and the Learner.
- **Skills** (`.kiro/skills/*/SKILL.md`): reusable procedures (npm inventory,
  OSV.dev scan, AI-component rules, findings schema, remediation, verification).
- **Steering** (`.kiro/steering/*.md`): the governing security policies.
- **Hooks** (`.kiro/hooks/*.json`): local automation.

Agents do their work with built-in tools (`read`, `write`, `shell`). The only
external call is to the public **OSV.dev** API for vulnerability intelligence.
No repository source leaves the machine, only package name+version coordinates.

> Runtime note: Phase 1 was first authored against kiro-cli 1.21.0 (2.x agent
> schema). The agents have since been upgraded to the **Kiro CLI v3** format
> (`permissions.rules`) and validate on kiro-cli 3.3.0; hooks use the
> `version:"v1"` array form.

## The agents

| Agent | Role | Writes? |
|---|---|---|
| `supplaiguard-coordinator` | Orchestrates the lifecycle via sub-agent delegation | no |
| `supplaiguard-discovery` | Inventories deps, MCP configs, agent defs | no (read-only) |
| `supplaiguard-threat-analysis` | OSV.dev scan + AI-component rule checks → findings | no (shell = OSV only) |
| `supplaiguard-remediation` | Approval-gated fixes (scoped writes, denies secrets) | yes (gated) |
| `supplaiguard-verification` | Re-runs checks; resolves findings only if the check clears | no (shell = OSV only) |
| `supplaiguard-reviewer` | Independent post-task review on a **different model** | no (read-only) |
| `supplaiguard-learner` | Reviews every merged learn report in CI and proposes rule or fixture changes as an issue | no (read-only, no shell) |

## Learn: what it does today

Each scan run by the Threat Analysis and Verification agents (or by you with `--history`) appends one line to
`.supplaiguard/history.jsonl` in the scanned repo. The line holds the date, scanner version, branch, commit,
whether the scan was complete, and for each finding only its type, rule, component, severity and one of
`new`, `remaining` or `recurred`, plus which findings were resolved since the last complete scan. It never
stores evidence, file paths, file contents or secrets.

The next run starts from it: the Threat Analysis agent runs `--learn-report` and tells you which findings came
back after being fixed, which have stayed open across the last three runs, and which rules fire most. An
incomplete scan (for example OSV.dev unreachable) is recorded as incomplete and never counts as a fix.
Recurring false positives are proposed to you as suppressions; nothing is suppressed automatically.

```bash
python3 scanner/sg_scan.py /path/to/repo --history      # scan and record
python3 scanner/sg_scan.py /path/to/repo --learn-report # what has been learned so far
```

Learn is advisory: it never changes findings or exit codes. Commit the history file or add it to
`.gitignore`, as you prefer. Across repositories, the opt-in CI report (`report-fix.yml`) turns each approved and merged
fix into a learn PR here, and `learn-review.yml` has the Learner agent review all of them. Rule changes stay a
maintainer's decision (R17.5). A scheduled steward on Kiro Crew is a future option: the SupplAIGuard Steward, a Kiro Crew app in its own repository (https://github.com/Fabr1ce/supplaiguard-steward).

## Running a scan (local)

From a target repository (e.g. the bundled demo):

```bash
cd demo/vulnerable-ai-app
kiro-cli chat --agent supplaiguard-coordinator "Run a full SupplAIGuard scan."
```

The Coordinator runs: **discover → analyze → remediate (with your approval) →
verify → learn**, then prints a consolidated report that starts with the fix branch, commit and PR. Remediation only writes after you
approve, and a finding is `resolved` only after verification re-checks it.

## Automation hooks

- **Git pre-commit hook** (`hooks/pre-commit`, installed with `hooks/install-git-hook.sh`): scans the staged files with the
  deterministic scanner and blocks the commit on findings at or above `high` or on an incomplete scan. Together with
  `examples/consumer-full-loop.yml` (scan on PR open and on push, draft fix PR, learn PR after a merge) the loop runs from
  your machine to the merged pull request. See [Operations](docs/operations.md).
- **Local fix branch** (full mode, `install.sh --git-hook --full-scan`): on findings the Remediation agent fixes a copy,
  the fix gate and the scanner check it, and the hook commits it to a new local `supplaiguard/fix-<time>` branch. Nothing is pushed and your working tree is untouched.
- **Kiro credits** used by each agent run are reported in the job summary and in fix PRs (`scanner/kiro_credits.py`).

Kiro hooks in `.kiro/hooks/`:

- `analyze-on-manifest-change.json`: re-runs analysis when
  `package.json`/`package-lock.json`/`mcp.json`/agent configs are saved.
- `verify-after-remediation.json`: requests verification after a write.
- `review-after-task.json`: on task completion (`Stop`), launches the
  **reviewer agent on a different model** (`kiro-cli chat --agent
  supplaiguard-reviewer`) to cross-check the work. Asks before running and is
  fail-safe (never blocks or discards completed work).

## Demo repositories

All demos are vulnerable on purpose. In `demo/`: `vulnerable-ai-app` (the regression corpus for the tests),
`haunted-storyteller`, `crypt-keeper-mcp` and `seance-gateway`. Separately: the private Ledgerlight repository
(the Playground shows counts only).
Fix PRs on the demos are merged to show the loop and then reverted by hand to restore the demo.

`demo/vulnerable-ai-app/` is deterministic and seeds:

- **Vulnerable dependency:** `lodash@4.17.4` (OSV advisories incl.
  `GHSA-29mw-wpgm-hmr9`; fixed in `4.17.21`).
- **Insecure MCP config** (`.kiro/settings/mcp.json`): wildcard `autoApprove`
  (rule MCP-001), unpinned `@latest` command (MCP-003), hardcoded secret
  (MCP-005).
- **Over-privileged agent** (`.kiro/agents/overprivileged.json`): `tools:["*"]`
  (AGT-001) and a bypass-safety instruction (SKL-002/005).

## Spec-driven development

This project is built spec-first. See:

- `.kiro/specs/supplaiguard/requirements.md`: EARS acceptance criteria.
- `.kiro/specs/supplaiguard/design.md`: architecture and component designs.
- `.kiro/specs/supplaiguard/tasks.md`: the implementation plan (traceable to
  requirements).
