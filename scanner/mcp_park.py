#!/usr/bin/env python3
"""Park MCP configs where Kiro will not start them, and put them back afterwards.

    mcp_park.py park    WORK MAP   move every mcp.json / .mcp.json into WORK/.sg-mcp-disabled/, write MAP (exit 2 if one stays active)
    mcp_park.py restore WORK MAP   move them back to their original paths before the fix gate runs

Why: a fix job runs Kiro inside a copy of an untrusted repository, and Kiro starts the MCP servers in
`<workspace>/.kiro/settings/mcp.json` without a prompt. Renaming the file to `mcp.json.disabled` stopped that, but the
Remediation agent could then never fix an MCP finding: Kiro's built-in scope rule denies writes under `.kiro/settings/`,
and the agent's own rules only allow files named `mcp.json`. Here each config keeps the name `mcp.json`, in a folder Kiro
does not load: `.sg-mcp-disabled/<original folder, "/" replaced by "__">/mcp.json`. No agent permission changes.

MAP is written OUTSIDE the copy, so the agent cannot change where files are restored to. Anything the agent adds inside
the parking folder is left there on restore, so the fix gate sees it and refuses it. Standard library only.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

PARK = ".sg-mcp-disabled"
NAMES = ("mcp.json", ".mcp.json")
SKIP = {".git", "node_modules", ".venv", "dist", PARK}


def _active(work: Path) -> list[Path]:
    found = []
    for dirpath, dirnames, filenames in os.walk(work):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        found += [Path(dirpath) / f for f in filenames if f in NAMES]
    return sorted(found)


def _slot(rel: Path, used: set[str]) -> str:
    folder = rel.parent.as_posix()
    enc = "_root" if folder in ("", ".") else folder.replace("/", "__")
    if rel.name == ".mcp.json":
        enc += "__dot"
    slot, n = enc, 2
    while slot in used:
        slot, n = f"{enc}__{n}", n + 1
    used.add(slot)
    return slot


def park(work: Path, mapfile: Path) -> int:
    entries, used = [], set()
    for src in _active(work):
        if src.is_symlink():
            print(f"refusing to park a symlink: {src.relative_to(work).as_posix()}", file=sys.stderr)
            return 2
        rel = src.relative_to(work)
        dst = work / PARK / _slot(rel, used) / "mcp.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        entries.append({"parked": dst.relative_to(work).as_posix(), "original": rel.as_posix()})
    mapfile.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    if _active(work):  # fail closed: nothing Kiro would load as an MCP config may remain
        print("an MCP config is still active in the copy", file=sys.stderr)
        return 2
    print(f"parked {len(entries)} MCP config(s)")
    return 0


def restore(work: Path, mapfile: Path) -> int:
    entries = json.loads(mapfile.read_text(encoding="utf-8"))
    for e in entries:
        parked, original = work / e["parked"], work / e["original"]
        if not (parked.is_file() and not parked.is_symlink()):
            continue  # the agent deleted it; the gate sees the deletion
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(parked), str(original))
    park_dir = work / PARK
    if park_dir.is_dir():
        for d in sorted((p for p in park_dir.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()
        if not any(park_dir.iterdir()):
            park_dir.rmdir()
    print(f"restored {len(entries)} MCP config(s)")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[1] not in ("park", "restore"):
        print(__doc__, file=sys.stderr)
        return 2
    work, mapfile = Path(argv[2]), Path(argv[3])
    return park(work, mapfile) if argv[1] == "park" else restore(work, mapfile)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
