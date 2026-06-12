#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

python -m pip install -e .
egrc demo --root .
egrc check \
  --claim examples/false-green-claim.json \
  --root . \
  --out .egrc/reports/example-report.json \
  --wound-out .egrc/wounds/example-wound.json || true
egrc seal \
  --report .egrc/reports/example-report.json \
  --out .egrc/seals/example-seal.json
egrc rehydrate \
  --seal .egrc/seals/example-seal.json \
  --out .egrc/rehydration-context.json
