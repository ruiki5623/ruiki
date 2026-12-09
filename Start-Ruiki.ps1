param(
    [Parameter(Mandatory=$true)][string]$Python,
    [switch]$Cli,
    [switch]$StartModel,
    [switch]$Check,
    [string]$Baseline = 'L:\Ruiki\R25'
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$exe = (Resolve-Path -LiteralPath $Python).Path
Push-Location -LiteralPath $root
try {
    if ($StartModel -and $Check) { throw 'Choose StartModel or Check, not both' }
    $argsRuiki = @('-B','-m','ruiki.product','--model-port','8080','--deadline','60')
    if ($Cli) { $argsRuiki += '--cli' }
    if ($StartModel) { $argsRuiki += @('--start-owned-model','--baseline',$Baseline) }
    if ($Check) { $argsRuiki += '--check' }
    & $exe @argsRuiki
    if ($LASTEXITCODE -ne 0) { throw 'Ruiki product session failed' }
} finally { Pop-Location }
