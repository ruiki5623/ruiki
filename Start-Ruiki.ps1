param(
    [Parameter(Mandatory=$true)][string]$Python,
    [switch]$Cli
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$exe = (Resolve-Path -LiteralPath $Python).Path
Push-Location -LiteralPath $root
try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    & $exe -B -m ruiki.product --help | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Ruiki import/preflight failed' }
    $argsRuiki = @('-B','-m','ruiki.product','--model-port','8080','--deadline','60')
    if ($Cli) { $argsRuiki += '--cli' }
    & $exe @argsRuiki
    if ($LASTEXITCODE -ne 0) { throw 'Ruiki product session failed' }
} finally { Pop-Location }
