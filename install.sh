#!/usr/bin/env bash
# SupplAIGuard global installer.
#
# Kiro CLI only discovers workspace agents in the *current* directory's
# .kiro/agents. To run SupplAIGuard from ANY repository, this script installs
# the agents globally (~/.kiro/agents) and the policies/skills they reference
# under ~/.kiro/supplaiguard/ (kept out of ~/.kiro/steering so they are not
# injected into unrelated chats).
#
# Usage:  ./install.sh [--dry-run] | ./install.sh --uninstall
#         ./install.sh --git-hook[=DIR] [--full-scan]   also add the pre-commit hook to a repository (default: current directory)
#
# The git hook is OFF unless you pass --git-hook. It scans the staged files with the deterministic scanner and blocks the
# commit on findings. --full-scan also turns on `supplaiguard.full` in that repository, so a passing commit then runs
# `kiro-cli chat --agent supplaiguard-coordinator "Run a full SupplAIGuard scan."` (uses Kiro credits).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIRO_HOME="${KIRO_HOME:-$HOME/.kiro}"
AGENTS_DST="$KIRO_HOME/agents"
SG_DST="$KIRO_HOME/supplaiguard"
DRY=0
UNINSTALL=0
GIT_HOOK=""
FULL_SCAN=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --git-hook) GIT_HOOK="$PWD" ;;
    --git-hook=*) GIT_HOOK="${arg#--git-hook=}" ;;
    --full-scan) FULL_SCAN=1 ;;
    -h|--help) sed -n '2,16p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

run() { if [ "$DRY" -eq 1 ]; then echo "[dry-run] $*"; else "$@"; fi; }

if [ "$UNINSTALL" -eq 1 ]; then
  for f in "$SRC"/.kiro/agents/supplaiguard-*.json; do
    run rm -f "$AGENTS_DST/$(basename "$f")"
  done
  for p in "$SRC"/.kiro/agents/prompts/*.md; do
    run rm -f "$AGENTS_DST/prompts/$(basename "$p")"
  done
  run rm -rf "$SG_DST"
  echo "SupplAIGuard uninstalled from $KIRO_HOME"
  exit 0
fi

command -v kiro-cli >/dev/null || echo "WARN: kiro-cli not found on PATH" >&2

run mkdir -p "$AGENTS_DST/prompts" "$SG_DST/steering" "$SG_DST/skills"

# Policies and skills the agents load via file://~/.kiro/supplaiguard/...
run cp -f "$SRC"/.kiro/steering/*.md "$SG_DST/steering/"
for d in "$SRC"/.kiro/skills/sg-*/; do
  run mkdir -p "$SG_DST/skills/$(basename "$d")"
  run cp -f "$d"SKILL.md "$SG_DST/skills/$(basename "$d")/SKILL.md"
done

# Deterministic scanner the threat-analysis and verification agents run first
run mkdir -p "$SG_DST/scanner"
# sg_scan.py imports its stdlib-only sibling modules, so they travel with it.
for m in sg_scan.py sg_guard.py github_fetch.py fix_gate.py kiro_credits.py mcp_park.py; do
  run cp -f "$SRC/scanner/$m" "$SG_DST/scanner/$m"
done

# Git and Kiro commit hooks (the hook is only installed into a repository when --git-hook is given)
run mkdir -p "$SG_DST/hooks"
for h in pre-commit kiro-commit-gate.sh install-git-hook.sh sg-fix-branch.sh; do
  run cp -f "$SRC/hooks/$h" "$SG_DST/hooks/$h"
done

# Agent prompts (referenced relatively as ./prompts/*.md)
run cp -f "$SRC"/.kiro/agents/prompts/*.md "$AGENTS_DST/prompts/"

# Agent configs. The reviewer reads this repo's spec, so point it at the
# absolute checkout path instead of a cwd-relative one.
for f in "$SRC"/.kiro/agents/supplaiguard-*.json; do
  dst="$AGENTS_DST/$(basename "$f")"
  if [ "$DRY" -eq 1 ]; then
    echo "[dry-run] install $f -> $dst"
  else
    sed "s#file://\.kiro/specs/#file://$SRC/.kiro/specs/#" "$f" > "$dst"
    kiro-cli agent validate --path "$dst" >/dev/null
  fi
done

cat <<EOF

SupplAIGuard installed.
  agents : $AGENTS_DST/supplaiguard-*.json
  assets : $SG_DST

Run from ANY repository:
  cd /path/to/repo
  kiro-cli chat --agent supplaiguard-coordinator "Run a full SupplAIGuard scan."
EOF

if [ -n "$GIT_HOOK" ]; then
  if [ "$DRY" -eq 1 ]; then
    echo "[dry-run] install the pre-commit hook into $GIT_HOOK (full scan: $FULL_SCAN)"
  else
    (cd "$GIT_HOOK" && bash "$SRC/hooks/install-git-hook.sh")
    if [ "$FULL_SCAN" -eq 1 ]; then
      git -C "$GIT_HOOK" config supplaiguard.full true
      echo "Full scan on commit: ON (git config supplaiguard.full true; turn off with: git config supplaiguard.full false)"
    fi
  fi
fi
