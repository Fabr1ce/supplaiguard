"""Every bash `run:` block in the workflows must parse. A stray quote once ended a prompt string early, bash ran the rest
as a command (exit 127) and the agent never started. `bash -n` catches that without running anything.

Standard library only: `run: |` blocks are read by indentation, so no YAML package is needed and the test never skips
for a missing dependency.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted([*(ROOT / ".github" / "workflows").glob("*.yml"), *(ROOT / "examples").glob("*.yml")])
EXPR = re.compile(r"\$\{\{.*?\}\}", re.S)
RUN = re.compile(r"^(\s*)(?:-\s+)?run:\s*\|[-+]?\s*$")
STEP_START = re.compile(r"^\s*-\s+\S")


def _blocks(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        m = RUN.match(line)
        if not m:
            continue
        # The step this run belongs to: walk back to its "- " line, then look for a non-bash shell in that step.
        start = i
        while start > 0 and not STEP_START.match(lines[start]):
            start -= 1
        end = i + 1
        body: list[str] = []
        key_indent = len(m.group(1))
        while end < len(lines) and (not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > key_indent):
            body.append(lines[end])
            end += 1
        nxt = end
        while nxt < len(lines) and not STEP_START.match(lines[nxt]) and (len(lines[nxt]) - len(lines[nxt].lstrip()) >= key_indent or not lines[nxt].strip()):
            nxt += 1
        step = "\n".join(lines[start:nxt])
        if re.search(r"^\s*shell:\s*(pwsh|powershell|cmd|python)", step, re.M):
            continue
        yield pytest.param("\n".join(body), id=f"{path.name}:{i + 1}")


CASES = [c for p in FILES for c in _blocks(p)]


def test_run_blocks_are_found():
    assert len(CASES) > 20


ASSIGN = re.compile(r"^\s*[A-Za-z_]\w*='")
WHOLE = re.compile(r"""^\s*[A-Za-z_]\w*='[^']*'(?:"[^"]*"'[^']*')*\s*$""")  # also 'a'"$b"'c', a deliberate join


@pytest.mark.parametrize("script", CASES)
def test_single_quoted_assignments_are_one_string(script: str):
    # `bash -n` cannot see this bug: a quote inside a single-quoted value ends it early, and the rest of the line is still
    # valid shell (a comment, or words run as a command). Each `name='...'` line must be exactly one quoted string.
    bad = [line.strip()[:80] for line in script.splitlines() if ASSIGN.match(line) and not WHOLE.match(line)]
    assert not bad, f"a single quote inside a single-quoted value ends it early; use an env: block instead: {bad}"


@pytest.mark.skipif(os.name == "nt" or shutil.which("bash") is None, reason="needs a POSIX bash")
@pytest.mark.parametrize("script", CASES)
def test_run_block_parses(script: str):
    # ${{ }} is replaced by GitHub before bash sees the script; a placeholder keeps the syntax check honest.
    r = subprocess.run(["bash", "-n"], input=EXPR.sub("PLACEHOLDER", script), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
