#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

HERMES_REPO="${1:-$HOME/OneDrive/Desktop/hermes-agent-evo}"

egrc hermes-import \
  --repo "$HERMES_REPO" \
  --out-dir .egrc/hermes \
  --check || true

egrc story-audit \
  --text "$HERMES_REPO/README.md" \
  --evidence .egrc/hermes/hermes-import-summary.json \
  --out .egrc/reports/hermes-readme-story-audit.json
