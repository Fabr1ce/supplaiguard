"""hooks/pre-commit: runs the scanner on the staged snapshot, only when a relevant file is staged, and blocks on failure."""
import os
import stat
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "pre-commit"


def _bash() -> str:
    """The bash that git uses. On Windows, plain `bash` can be the WSL launcher, so take Git for Windows' own bash."""
    if os.name != "nt":
        return "bash"
    out = subprocess.run(["git", "--exec-path"], capture_output=True, text=True).stdout.strip()
    root = Path(out).parents[2]  # <git>/mingw64/libexec/git-core -> <git>
    for c in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
        if c.is_file():
            return str(c)
    pytest.skip("Git Bash not found")


BASH = _bash() if os.name != "nt" else None
INSTALL = Path(__file__).resolve().parents[2] / "hooks" / "install-git-hook.sh"


def git(cwd, *a, env=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, env=env)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@t")
    git(tmp_path, "config", "user.name", "t")
    return tmp_path


def fake_scanner(tmp_path, code):
    p = tmp_path.parent / f"fake_{tmp_path.name}_{code}.py"
    p.write_text(f"import sys, pathlib\npathlib.Path(sys.argv[1], '..').resolve()\n"
                 f"open({(tmp_path / 'called').as_posix()!r}, 'a', encoding='utf-8').write(' '.join(sys.argv[1:]) + '\\n')\nsys.exit({code})\n")
    return p


def run_hook(repo, scanner, **env):
    e = {**os.environ, "SUPPLAIGUARD_SCANNER": str(scanner), "HOME": str(repo.parent), **env}
    return subprocess.run([BASH or _bash(), str(HOOK)], cwd=repo, capture_output=True, text=True, env=e)


def stage(repo, name, text="{}"):
    f = repo / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    git(repo, "add", name)


def test_clean_scan_allows_commit_and_scans_the_snapshot(repo):
    stage(repo, "package.json")
    r = run_hook(repo, fake_scanner(repo, 0))
    assert r.returncode == 0, r.stderr
    called = (repo / "called").read_text()
    assert "--environment local" in called and "--fail-on high" in called
    assert str(repo) not in called.split()[0]  # a temporary snapshot, not the working tree


def test_findings_block_the_commit(repo):
    stage(repo, ".kiro/settings/mcp.json")
    r = run_hook(repo, fake_scanner(repo, 1))
    assert r.returncode == 1 and "Commit blocked" in r.stderr


def test_incomplete_scan_blocks_the_commit(repo):
    stage(repo, "requirements.txt", "flask\n")
    r = run_hook(repo, fake_scanner(repo, 2))
    assert r.returncode == 2 and "not a clean scan" in r.stderr


def test_irrelevant_files_do_not_start_a_scan(repo):
    stage(repo, "README.md", "hi")
    r = run_hook(repo, fake_scanner(repo, 1))
    assert r.returncode == 0 and not (repo / "called").exists()


def test_skip_variable_and_bad_settings(repo):
    stage(repo, "package.json")
    assert run_hook(repo, fake_scanner(repo, 1), SKIP_SUPPLAIGUARD="1").returncode == 0
    assert run_hook(repo, fake_scanner(repo, 0), SUPPLAIGUARD_FAIL_ON="nope").returncode == 2
    assert run_hook(repo, repo / "missing.py").returncode == 2


def test_suppressions_come_from_head_not_the_index(repo):
    stage(repo, ".supplaiguard/suppressions.json", "[]")
    git(repo, "commit", "-qm", "base", "--no-verify")
    stage(repo, ".supplaiguard/suppressions.json", '[{"hidden": true}]')
    stage(repo, "package.json")
    run_hook(repo, fake_scanner(repo, 0))
    assert "--suppressions" in (repo / "called").read_text()


def test_installer_copies_hook_and_protects_foreign_hooks(repo):
    r = subprocess.run([BASH or _bash(), str(INSTALL)], cwd=repo, capture_output=True, text=True)
    dst = repo / ".git" / "hooks" / "pre-commit"
    assert r.returncode == 0 and dst.exists()
    if os.name != "nt":  # Windows has no execute bit; Git for Windows runs the hook anyway
        assert dst.stat().st_mode & stat.S_IXUSR
    dst.write_text("#!/bin/sh\necho mine\n")
    assert subprocess.run([BASH or _bash(), str(INSTALL)], cwd=repo, capture_output=True, text=True).returncode == 1
    assert dst.read_text().startswith("#!/bin/sh\necho mine")
    assert subprocess.run([BASH or _bash(), str(INSTALL), "--force"], cwd=repo, capture_output=True, text=True).returncode == 0


def test_scan_all_setting_scans_any_change(repo):
    stage(repo, "src/app.ts", "x")
    assert run_hook(repo, fake_scanner(repo, 1)).returncode == 0
    git(repo, "config", "supplaiguard.scanAll", "true")
    assert run_hook(repo, fake_scanner(repo, 1)).returncode == 1
    git(repo, "config", "supplaiguard.scanAll", "false")
    assert run_hook(repo, fake_scanner(repo, 1), SUPPLAIGUARD_SCAN_ALL="1").returncode == 1


def fake_kiro(tmp_path, code=0):
    d = tmp_path.parent / f"bin_{tmp_path.name}_{code}"
    d.mkdir(exist_ok=True)
    k = d / "kiro-cli"
    k.write_text(f"#!/bin/sh\necho \"$@\" >> '{(tmp_path / 'kiro_called').as_posix()}'\nexit {code}\n", newline="\n")
    k.chmod(0o755)
    return str(d) + os.pathsep + os.environ["PATH"]


def test_full_mode_is_off_by_default_and_runs_the_coordinator_when_on(repo):
    stage(repo, "package.json")
    path = fake_kiro(repo)
    assert run_hook(repo, fake_scanner(repo, 0), PATH=path).returncode == 0
    assert not (repo / "kiro_called").exists()
    git(repo, "config", "supplaiguard.full", "true")
    r = run_hook(repo, fake_scanner(repo, 0), PATH=path)
    assert r.returncode == 0
    assert "--agent supplaiguard-coordinator" in (repo / "kiro_called").read_text()
    assert "Run a full SupplAIGuard scan." in (repo / "kiro_called").read_text()


def test_full_mode_does_not_run_after_a_failed_scan_and_never_blocks_by_itself(repo):
    stage(repo, "package.json")
    git(repo, "config", "supplaiguard.full", "true")
    assert run_hook(repo, fake_scanner(repo, 1), PATH=fake_kiro(repo)).returncode == 1
    assert not (repo / "kiro_called").exists()
    r = run_hook(repo, fake_scanner(repo, 0), PATH=fake_kiro(repo, 3))
    assert r.returncode == 0 and "did not finish" in r.stderr


GATE = HOOK.parent / "kiro-commit-gate.sh"


def gate(repo, command, scanner_code, tool="execute_bash"):
    import json
    e = {**os.environ, "SUPPLAIGUARD_SCANNER": str(fake_scanner(repo, scanner_code)), "HOME": str(repo.parent)}
    return subprocess.run([BASH or _bash(), str(GATE)], cwd=repo, input=json.dumps({"tool_name": tool, "tool_input": {"command": command}}), capture_output=True, text=True, env=e)


def test_kiro_gate_blocks_real_commits_only(repo):
    stage(repo, "package.json")
    assert gate(repo, "git commit -m x", 1).returncode == 2
    assert gate(repo, "cd sub && git commit -am 'msg'", 1).returncode == 2
    assert gate(repo, "git -C . commit -m x", 1).returncode == 2
    assert gate(repo, "GIT_AUTHOR_NAME=a git commit -m x", 1).returncode == 2
    assert gate(repo, "git commit -m x", 0).returncode == 0
    # the words appear, but nothing commits
    assert gate(repo, "ls -la", 1).returncode == 0
    assert gate(repo, "echo 'run git commit later'", 1).returncode == 0
    assert gate(repo, "python3 - <<'E'\nprint('git commit')\nE", 1).returncode == 0
    assert gate(repo, "git status", 1).returncode == 0
    assert gate(repo, "not json", 1).returncode == 0
