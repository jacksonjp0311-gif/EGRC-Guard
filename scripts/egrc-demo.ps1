Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

python -m pip install -e .
egrc demo --root .
egrc check `
  --claim examples\false-green-claim.json `
  --root . `
  --out .egrc\reports\example-report.json `
  --wound-out .egrc\wounds\example-wound.json
if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 2) { exit $LASTEXITCODE }
egrc seal `
  --report .egrc\reports\example-report.json `
  --out .egrc\seals\example-seal.json
egrc rehydrate `
  --seal .egrc\seals\example-seal.json `
  --out .egrc\rehydration-context.json
