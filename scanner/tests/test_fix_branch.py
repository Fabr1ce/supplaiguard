"""hooks/sg-fix-branch.sh: in full mode a blocked commit gets a local fix branch, and nothing else in the repository changes.

Uses the real fix_gate.py, sg_guard.py and kiro_credits.py, a fake scanner (findings until package.json says "fixed")
and a fake kiro-cli that edits files in its working directory the way the agent would.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "hooks" / "pre-commit"
FIXER = ROOT / "hooks" / "sg-fix-branch.sh"
pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX shell fakes; the Windows CI covers the hook itself")

FAKE_SCANNER = r'''
import json, pathlib, sys
repo = pathlib.Path(sys.argv[1])
pkg = repo / "package.json"
fixed = pkg.is_file() and "fixed" in pkg.read_text(encoding="utf-8")
findings = [] if fixed else [{"id": "SG-001", "type": "vulnerable_dependency", "rule_id": None, "severity": "high",
                              "component": "lodash", "source": "package-lock.json", "evidence": ["GHSA-x"]}]
if "json" in sys.argv:
    print(json.dumps({"findings": findings, "errors": []}))
sys.exit(1 if findings else 0)
'''


def fake_kiro(bindir: Path, body: str) -> None:
    k = bindir / "kiro-cli"
    k.write_text("#!/bin/sh\n[ \"$1\" = agent ] && { echo \"$@\" >> agent_calls.log; exit 0; }\n" + body + "\n"
                 "printf '%s\\n' '{\"type\":\"metadata\",\"data\":{\"meteringUsage\":[{\"value\":0.5,\"unit\":\"credit\"}]}}'\n"
                 "printf '%s\\n' '{\"type\":\"runFinished\",\"data\":{\"finalText\":\"Bumped lodash.\\nNEEDS HUMAN: none\"}}'\n")
    k.chmod(0o755)


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


@pytest.fixture
def setup(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    (repo / "README.md").write_text("hi\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base", "--no-verify")
    git(repo, "config", "supplaiguard.full", "true")
    sdir = tmp_path / "sg"
    sdir.mkdir()
    (sdir / "sg_scan.py").write_text(FAKE_SCANNER)
    for m in ("sg_guard.py", "fix_gate.py", "kiro_credits.py", "mcp_park.py"):
        shutil.copy(ROOT / "scanner" / m, sdir / m)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    # the staged change the commit is about
    (repo / "package.json").write_text('{"dependencies": {"lodash": "4.17.4"}}\n')
    (repo / "app.js").write_text("console.log(1)\n")
    git(repo, "add", "-A")
    env = {**os.environ, "SUPPLAIGUARD_SCANNER": str(sdir / "sg_scan.py"), "SUPPLAIGUARD_FIX_SCRIPT": str(FIXER),
           "HOME": str(tmp_path), "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}"}
    return repo, bindir, env


def run_hook(repo, env):
    return subprocess.run(["bash", str(HOOK)], cwd=repo, capture_output=True, text=True, env=env)


def state(repo):
    return (git(repo, "status", "--porcelain").stdout, git(repo, "diff", "--cached").stdout,
            git(repo, "rev-parse", "HEAD").stdout, git(repo, "branch", "--show-current").stdout)


def fix_branches(repo):
    return [b.strip() for b in git(repo, "branch", "--list", "supplaiguard/fix-*", "--format=%(refname:short)").stdout.split()]


def test_blocked_commit_gets_a_local_fix_branch_and_nothing_else_changes(setup):
    repo, bindir, env = setup
    fake_kiro(bindir, """sed 's/4.17.4/4.17.21", "fixed": "yes/' package.json > p.tmp && mv p.tmp package.json""")
    before = state(repo)
    r = run_hook(repo, env)
    assert r.returncode == 1, r.stdout + r.stderr  # the commit stays blocked
    assert state(repo) == before  # working tree, index, HEAD and current branch untouched
    [branch] = fix_branches(repo)
    out = r.stdout + r.stderr
    assert f"made branch {branch} (not pushed)" in out and "Kiro credits used: 0.50" in out
    assert "1 findings before, 0 after" in out
    # two commits on top of HEAD: the staged changes, then the fix with only the allowed file
    assert git(repo, "rev-parse", f"{branch}~2").stdout == before[2]
    assert git(repo, "diff", "--name-only", f"{branch}~1", branch).stdout.split() == ["package.json"]
    assert "4.17.21" in git(repo, "show", f"{branch}:package.json").stdout
    assert git(repo, "show", f"{branch}~1:app.js").stdout == "console.log(1)\n"  # the staged change is kept
    assert not git(repo, "ls-tree", "-r", "--name-only", branch).stdout.count("findings.untrusted.txt")
    msg = git(repo, "log", "-1", "--format=%B", branch).stdout
    assert "Tests were not run" in msg and "NEEDS HUMAN: none" in msg


def test_a_change_outside_the_allow_list_makes_no_branch(setup):
    repo, bindir, env = setup
    fake_kiro(bindir, "echo 'evil()' >> app.js")
    r = run_hook(repo, env)
    assert r.returncode == 1 and not fix_branches(repo)
    assert "not allowed" in r.stderr


def test_an_agent_that_touches_the_real_repository_makes_no_branch(setup):
    repo, bindir, env = setup
    fake_kiro(bindir, f"""echo x >> '{repo}/README.md'; sed 's/4.17.4/4.17.21/' package.json > p.tmp && mv p.tmp package.json""")
    r = run_hook(repo, env)
    assert r.returncode == 1 and not fix_branches(repo)
    assert "working tree or index changed while Kiro ran" in r.stderr


def test_full_mode_off_makes_no_branch_and_runs_no_agent(setup):
    repo, bindir, env = setup
    fake_kiro(bindir, f"touch '{repo.parent}/kiro_ran'")
    git(repo, "config", "supplaiguard.full", "false")
    r = run_hook(repo, env)
    assert r.returncode == 1 and not fix_branches(repo) and not (repo.parent / "kiro_ran").exists()


def test_a_shadowing_agent_in_the_repository_stops_the_fix(setup):
    repo, bindir, env = setup
    fake_kiro(bindir, f"touch '{repo.parent}/kiro_ran'")
    (repo / ".kiro" / "agents").mkdir(parents=True)
    (repo / ".kiro" / "agents" / "supplaiguard-remediation.json").write_text('{"tools": ["*"]}')
    git(repo, "add", "-A")
    r = run_hook(repo, env)
    assert r.returncode == 1 and not fix_branches(repo) and not (repo.parent / "kiro_ran").exists()
    assert "shadow" in r.stderr


def test_a_backup_kiro_leaves_next_to_an_agent_is_dropped_not_proposed(setup):
    repo, bindir, env = setup
    (repo / ".kiro" / "agents").mkdir(parents=True)
    (repo / ".kiro" / "agents" / "helper.json").write_text('{"name": "helper", "tools": ["read"]}')
    git(repo, "add", "-A")
    fake_kiro(bindir, "cp .kiro/agents/helper.json .kiro/agents/helper.json.bak; "
                      """sed 's/4.17.4/4.17.21", "fixed": "yes/' package.json > p.tmp && mv p.tmp package.json""")
    r = run_hook(repo, env)
    assert r.returncode == 1, r.stdout + r.stderr
    [branch] = fix_branches(repo)
    files = git(repo, "ls-tree", "-r", "--name-only", branch).stdout.split()
    assert ".kiro/agents/helper.json.bak" not in files
    assert git(repo, "diff", "--name-only", f"{branch}~1", branch).stdout.split() == ["package.json"]
