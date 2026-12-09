# Create the T&T exception workbench project (tutorial part 8.4) with the documented Rayfin CLI commands.
# Usage: ./setup_workbench.ps1 -AppName tt-workbench -WorkspaceName "<workspace name>" -WorkspaceId <id> -ModelId <id>
param(
  [Parameter(Mandatory = $true)][string]$AppName,
  [Parameter(Mandatory = $true)][string]$WorkspaceName,
  [Parameter(Mandatory = $true)][string]$WorkspaceId,
  [Parameter(Mandatory = $true)][string]$ModelId
)
$ErrorActionPreference = "Stop"
$Kit = Join-Path $PSScriptRoot "tt"
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Install Node.js first." }
if (Test-Path $AppName) { throw "The folder $AppName already exists. Pick another app name." }

Write-Host "== 1/4 Scaffolding $AppName from the data app template"
npm create "@microsoft/rayfin@latest" -- $AppName --template dataapp --workspace $WorkspaceName
if ($LASTEXITCODE -ne 0) { throw "Scaffolding failed." }
Set-Location $AppName

Write-Host "== 2/4 Adding the semantic model connector 'ttmodel' (TrackTraceUX)"
$out = npx rayfin connector add --type fabric-semanticmodel --workspace-id $WorkspaceId --item-id $ModelId `
  --name ttmodel --operations executeQuery 2>&1 | Tee-Object -Variable lines | Out-String
Write-Host $out
if ($LASTEXITCODE -ne 0) { throw "Adding the connector failed." }

Write-Host "== 3/4 Installing the connector packages"
$m = [regex]::Match($out, 'npm (install|i) [^`"\r\n]*@microsoft/rayfin[^`"\r\n]*')
if ($m.Success) {
  Write-Host "Running: $($m.Value)"
  Invoke-Expression $m.Value
} else {
  Write-Host "The CLI didn't print an install command this script recognizes. Run the npm install command it printed above."
}

Write-Host "== 4/4 Copying the T&T kit to $AppName/tt"
New-Item -ItemType Directory -Force -Path tt | Out-Null
Copy-Item -Path (Join-Path $Kit "*") -Destination tt -Recurse -Force
Write-Host ""
Write-Host "Done. Next: code . (give GitHub Copilot tt/copilot-prompt.md), npm run dev, npx rayfin up"
