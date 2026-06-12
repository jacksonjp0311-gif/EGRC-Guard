#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

egrc story-audit \
  --text examples/public-story-good.md \
  --out .egrc/reports/public-story-good-audit.json

egrc story-audit \
  --text examples/public-story-bad.md \
  --evidence examples/ci-failure.json \
  --out .egrc/reports/public-story-bad-audit.json || true
