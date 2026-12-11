param(
    [Parameter(Mandatory=$true)][string]$Python,
    [switch]$Cli,
    [switch]$StartModel,
    [switch]$Check,
    [string]$Baseline = 'L:\Ruiki\R25'
)
$ErrorActionPreference = 'Stop'
# Keep the Python exit status even if the calling PowerShell prefers native-command errors.
if (Test-Path Variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}
$root = $PSScriptRoot
$exe = (Resolve-Path -LiteralPath $Python).Path
Push-Location -LiteralPath $root
try {
    if ($StartModel -and $Check) { throw 'Choose StartModel or Check, not both' }
    $argsRuiki = @('-E','-B','-m','ruiki.product','--model-port','8080','--deadline','60')
    if ($Cli) { $argsRuiki += '--cli' }
    if ($StartModel) { $argsRuiki += @('--start-owned-model','--baseline',$Baseline) }
    if ($Check) { $argsRuiki += '--check' }
    & $exe @argsRuiki
    $exitCode = $LASTEXITCODE
} finally { Pop-Location }
exit $exitCode
