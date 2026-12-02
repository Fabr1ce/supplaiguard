<#
.SYNOPSIS
  Install the SupplAIGuard pre-commit hook into the git repository you run this from (Windows).
.DESCRIPTION
  Copies hooks\pre-commit into the repository's hooks directory (honours core.hooksPath). Git for Windows runs it with its
  bundled Git Bash, so no WSL is needed. It will not overwrite a pre-commit hook it did not install unless you pass -Force.
  Remove it by deleting that file.
.EXAMPLE
  cd C:\src\my-repo; C:\src\supplaiguard\hooks\install-git-hook.ps1
#>
[CmdletBinding()]
param([switch]$Force)
$ErrorActionPreference = "Stop"

$src = Join-Path $PSScriptRoot "pre-commit"
git rev-parse --git-dir *> $null
if ($LASTEXITCODE -ne 0) { Write-Error "Run this inside a git repository."; exit 2 }
$hooksDir = (git rev-parse --git-path hooks).Trim()
# git returns a path relative to the current location, and .NET file calls resolve relative paths against the process's
# start directory, not PowerShell's location. Make it absolute, or the hook lands in some other repository.
if (-not [IO.Path]::IsPathRooted($hooksDir)) { $hooksDir = Join-Path (Get-Location).ProviderPath $hooksDir }
$hooksDir = [IO.Path]::GetFullPath($hooksDir)
$dst = Join-Path $hooksDir "pre-commit"
New-Item -ItemType Directory -Force -Path $hooksDir | Out-Null
if ((Test-Path -LiteralPath $dst) -and -not $Force -and -not (Select-String -Quiet -LiteralPath $dst -Pattern "SupplAIGuard pre-commit hook")) {
  Write-Error "A different pre-commit hook exists at $dst. Re-run with -Force to replace it."
  exit 1
}
# Git Bash needs LF line endings; copy the bytes as they are instead of letting a checkout convert them.
$text = [IO.File]::ReadAllText($src).Replace("`r`n", "`n")
[IO.File]::WriteAllText($dst, $text, (New-Object Text.UTF8Encoding $false))
Write-Host "Installed: $dst"
Write-Host "It needs the scanner: run .\install.ps1 in the SupplAIGuard checkout once (or set SUPPLAIGUARD_SCANNER)."
