<#
.SYNOPSIS
  SupplAIGuard global installer for Windows (PowerShell 5.1 or 7). Same result as install.sh on Linux and macOS.

.DESCRIPTION
  Kiro CLI only discovers workspace agents in the current directory's .kiro\agents. To run SupplAIGuard from ANY
  repository, this installs the agents into ~\.kiro\agents and the policies, skills, scanner and hooks they use into
  ~\.kiro\supplaiguard (kept out of ~\.kiro\steering so they are not injected into unrelated chats).

  The git pre-commit hook is OFF unless you pass -GitHook. It scans the staged files with the deterministic scanner and
  blocks the commit on findings. -FullScan also turns on `supplaiguard.full` in that repository, so a passing commit then
  runs `kiro-cli chat --agent supplaiguard-coordinator "Run a full SupplAIGuard scan."` (uses Kiro credits).
  Git for Windows runs hooks with its own Git Bash, so the same hook works there.

.EXAMPLE
  .\install.ps1
  .\install.ps1 -DryRun
  .\install.ps1 -Uninstall
  .\install.ps1 -GitHook C:\src\my-repo -FullScan
#>
[CmdletBinding()]
param(
  [switch]$DryRun,
  [switch]$Uninstall,
  # Repository to add the pre-commit hook to. Pass "." for the current directory.
  [string]$GitHook = "",
  [switch]$FullScan
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version 3

$Src = $PSScriptRoot
$KiroHome = if ($env:KIRO_HOME) { $env:KIRO_HOME } else { Join-Path $HOME ".kiro" }
$AgentsDst = Join-Path $KiroHome "agents"
$SgDst = Join-Path $KiroHome "supplaiguard"

function Step([string]$What, [scriptblock]$Do) {
  if ($DryRun) { Write-Host "[dry-run] $What" } else { & $Do }
}
function Copy-To([string]$From, [string]$ToDir) {
  Step "copy $From -> $ToDir" { New-Item -ItemType Directory -Force -Path $ToDir | Out-Null; Copy-Item -Force -LiteralPath $From -Destination $ToDir }
}

if ($Uninstall) {
  Get-ChildItem (Join-Path $Src ".kiro\agents\supplaiguard-*.json") | ForEach-Object {
    $t = Join-Path $AgentsDst $_.Name; Step "remove $t" { Remove-Item -Force -ErrorAction SilentlyContinue -LiteralPath $t }
  }
  Get-ChildItem (Join-Path $Src ".kiro\agents\prompts\*.md") | ForEach-Object {
    $t = Join-Path $AgentsDst "prompts\$($_.Name)"; Step "remove $t" { Remove-Item -Force -ErrorAction SilentlyContinue -LiteralPath $t }
  }
  Step "remove $SgDst" { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue -LiteralPath $SgDst }
  Write-Host "SupplAIGuard uninstalled from $KiroHome"
  exit 0
}

$kiro = Get-Command kiro-cli -ErrorAction SilentlyContinue
if (-not $kiro) { Write-Warning "kiro-cli not found on PATH. Install it with:  irm 'https://cli.kiro.dev/install.ps1' | iex" }

# The agents' shell rules allow `python3 ~/.kiro/supplaiguard/scanner/sg_scan.py`. On Windows `python3` is often only a
# Microsoft Store stub, so check that it really runs Python 3.
$py3ok = $false
try { $v = & python3 -c "import sys; print(sys.version_info[0])" 2>$null; $py3ok = ($LASTEXITCODE -eq 0 -and "$v".Trim() -eq "3") } catch { }
if (-not $py3ok) {
  Write-Warning ("`python3` does not run Python 3 here. The scanner itself works with `python` or `py -3`, but the agents may " +
    "only run it as `python3`. Install Python from python.org and turn off the python3 App execution alias " +
    "(Settings > Apps > Advanced app settings > App execution aliases), or add a python3 alias.")
}

# Policies and skills the agents load via file://~/.kiro/supplaiguard/...
Get-ChildItem (Join-Path $Src ".kiro\steering\*.md") | ForEach-Object { Copy-To $_.FullName (Join-Path $SgDst "steering") }
Get-ChildItem (Join-Path $Src ".kiro\skills") -Directory -Filter "sg-*" | ForEach-Object {
  Copy-To (Join-Path $_.FullName "SKILL.md") (Join-Path $SgDst "skills\$($_.Name)")
}

# Deterministic scanner (standard library only) and its sibling modules
foreach ($m in "sg_scan.py", "sg_guard.py", "github_fetch.py", "fix_gate.py", "kiro_credits.py", "mcp_park.py") { Copy-To (Join-Path $Src "scanner\$m") (Join-Path $SgDst "scanner") }

# Git and Kiro commit hooks. A hook is only added to a repository when -GitHook is given.
foreach ($h in "pre-commit", "kiro-commit-gate.sh", "install-git-hook.sh", "install-git-hook.ps1", "sg-fix-branch.sh") {
  Copy-To (Join-Path $Src "hooks\$h") (Join-Path $SgDst "hooks")
}

# Agent prompts (referenced relatively as ./prompts/*.md)
Get-ChildItem (Join-Path $Src ".kiro\agents\prompts\*.md") | ForEach-Object { Copy-To $_.FullName (Join-Path $AgentsDst "prompts") }

# Agent configs. The reviewer reads this repository's spec, so point it at the absolute checkout path (forward slashes).
$srcUri = ($Src -replace '\\', '/')
Get-ChildItem (Join-Path $Src ".kiro\agents\supplaiguard-*.json") | ForEach-Object {
  $dst = Join-Path $AgentsDst $_.Name
  if ($DryRun) { Write-Host "[dry-run] install $($_.FullName) -> $dst"; return }
  New-Item -ItemType Directory -Force -Path $AgentsDst | Out-Null
  $text = [IO.File]::ReadAllText($_.FullName, [Text.Encoding]::UTF8).Replace("file://.kiro/specs/", "file://$srcUri/.kiro/specs/")
  [IO.File]::WriteAllText($dst, $text, (New-Object Text.UTF8Encoding $false))  # UTF-8 without a BOM
  if ($kiro) {
    & kiro-cli agent validate --path $dst | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "kiro-cli agent validate failed for $dst" }
  }
}

Write-Host ""
Write-Host "SupplAIGuard installed."
Write-Host "  agents : $AgentsDst\supplaiguard-*.json"
Write-Host "  assets : $SgDst"
Write-Host ""
Write-Host "Run from ANY repository:"
Write-Host "  cd C:\path\to\repo"
Write-Host "  kiro-cli chat --agent supplaiguard-coordinator `"Run a full SupplAIGuard scan.`""

if ($GitHook) {
  if ($DryRun) { Write-Host "[dry-run] install the pre-commit hook into $GitHook (full scan: $([bool]$FullScan))"; exit 0 }
  Push-Location $GitHook
  try {
    & (Join-Path $Src "hooks\install-git-hook.ps1")
    if ($FullScan) {
      git config supplaiguard.full true
      Write-Host "Full scan on commit: ON (turn off with: git config supplaiguard.full false)"
    }
  } finally { Pop-Location }
}
