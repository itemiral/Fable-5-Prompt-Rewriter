#!/usr/bin/env bash
# One-line setup: install the CLI and wire up auto-capture in Claude Code.
#   curl -fsSL .../install.sh | bash      (or just: bash install.sh)
set -euo pipefail
cd "$(dirname "$0")"

echo "==> Installing falsepos (stdlib only, no deps)"
python3 -m pip install -e . --quiet

echo "==> Installing the auto-capture hook into ~/.claude/settings.json"
falsepos install-hook

echo
echo "Done. From now on every Claude Code prompt is logged automatically."
echo "  • when you get bounced to Opus:  falsepos bounced"
echo "  • to see what's tripping the flag: falsepos analyze"
