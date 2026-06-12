Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

egrc story-audit `
  --text examples\public-story-good.md `
  --out .egrc\reports\public-story-good-audit.json

egrc story-audit `
  --text examples\public-story-bad.md `
  --evidence examples\ci-failure.json `
  --out .egrc\reports\public-story-bad-audit.json
if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 2) { exit $LASTEXITCODE }
