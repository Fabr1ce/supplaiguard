#!/usr/bin/env bash
# Kiro PreToolUse hook: run SupplAIGuard before an agent runs a git commit.
# Kiro passes the tool call as JSON on stdin. When a shell command runs `git commit` (as a command, not as text inside an
# argument, a heredoc or an echo), this runs the same scan as hooks/pre-commit on the STAGED files. Exit code 2 tells Kiro
# to block the command and show stderr to the agent.
# Limit: `git commit -a` stages at commit time, so files not yet staged are not part of the scan.
set -uo pipefail
input="$(cat)"
py=""
for c in python3 python py; do
  command -v "$c" >/dev/null 2>&1 || continue
  if [ "$c" = py ]; then "$c" -3 -c 'import sys' >/dev/null 2>&1 && { py="py -3"; break; }
  else "$c" -c 'import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)' >/dev/null 2>&1 && { py="$c"; break; }; fi
done
[ -n "$py" ] || { echo "SupplAIGuard: Python 3 not found; commit not scanned." >&2; exit 0; }
is_commit="$(printf '%s' "$input" | $py -c '
import json, re, sys
try:
    cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command", "")
except Exception:
    cmd = ""
# One simple command per segment. Quoted text and heredoc bodies are dropped first so words inside them never match.
cmd = re.sub(r"<<-?\s*[\"\x27]?(\w+)[\"\x27]?.*?^\s*\1\s*$", " ", cmd, flags=re.S | re.M)
cmd = re.sub(r"\"[^\"]*\"|\x27[^\x27]*\x27", "x", cmd)
pat = re.compile(r"^\s*(?:\w+=\S*\s+)*git(?:\s+-[Cc]\s+\S+)*\s+commit\b")
print("yes" if any(pat.match(seg) for seg in re.split(r"&&|\|\||;|\||\n", cmd)) else "no")
' 2>/dev/null)"
[ "$is_commit" = "yes" ] || exit 0

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
hook="$here/pre-commit"
[ -f "$hook" ] || hook="$HOME/.kiro/supplaiguard/hooks/pre-commit"
[ -f "$hook" ] || { echo "SupplAIGuard: pre-commit script not found; commit not scanned." >&2; exit 0; }
out="$(bash "$hook" 2>&1)"; code=$?
if [ "$code" -ne 0 ]; then
  printf '%s\n' "$out" >&2
  echo "SupplAIGuard blocked this commit. Fix the findings, or ask the user before skipping the scan." >&2
  exit 2
fi
exit 0
