param(
  [string]$HermesRepo = "$env:USERPROFILE\OneDrive\Desktop\hermes-agent-evo"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

egrc hermes-import `
  --repo $HermesRepo `
  --out-dir .egrc\hermes `
  --check
if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 2) { exit $LASTEXITCODE }

egrc story-audit `
  --text "$HermesRepo\README.md" `
  --evidence .egrc\hermes\hermes-import-summary.json `
  --out .egrc\reports\hermes-readme-story-audit.json
