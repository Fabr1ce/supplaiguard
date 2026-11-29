#!/usr/bin/env bash
# Install the SupplAIGuard pre-commit hook into the git repository you run this from.
#   cd /path/to/your/repo && /path/to/supplaiguard/hooks/install-git-hook.sh [--force]
# It copies hooks/pre-commit to the repository's hooks directory (it honours core.hooksPath). It will not overwrite a
# pre-commit hook it did not install unless you pass --force. Remove it by deleting that file.
set -euo pipefail
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/pre-commit"
force=0; [ "${1:-}" = "--force" ] && force=1
git rev-parse --git-dir >/dev/null 2>&1 || { echo "Run this inside a git repository." >&2; exit 2; }
dst="$(git rev-parse --git-path hooks)/pre-commit"
mkdir -p "$(dirname "$dst")"
if [ -e "$dst" ] && [ "$force" -ne 1 ] && ! grep -q "SupplAIGuard pre-commit hook" "$dst"; then
  echo "A different pre-commit hook exists at $dst. Re-run with --force to replace it." >&2
  exit 1
fi
cp -f "$src" "$dst"
chmod +x "$dst"
echo "Installed: $dst"
echo "It needs the scanner: run ./install.sh in the SupplAIGuard checkout once (or set SUPPLAIGUARD_SCANNER)."
