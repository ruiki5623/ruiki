param(
    [Parameter(Mandatory=$true)][string]$Python,
    [switch]$Cli,
    [switch]$StartModel,
    [switch]$Check,
    [switch]$Diagnose,
    [switch]$VerifyBaseline,
    [switch]$NoModel,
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
    if (($StartModel -and ($Check -or $NoModel -or $Diagnose)) -or ($Check -and ($NoModel -or $Diagnose)) -or ($NoModel -and $Diagnose)) {
        throw 'Choose at most one of StartModel, Check, NoModel or Diagnose'
    }
    if ($VerifyBaseline -and !$Diagnose) { throw 'VerifyBaseline requires Diagnose' }
    $argsRuiki = @('-E','-B','-m','ruiki.product','--model-port','8080','--deadline','60')
    if ($Cli) { $argsRuiki += '--cli' }
    if ($StartModel) { $argsRuiki += @('--start-owned-model','--baseline',$Baseline) }
    if ($Check) { $argsRuiki += '--check' }
    if ($Diagnose) { $argsRuiki += @('--diagnose','--baseline',$Baseline) }
    if ($VerifyBaseline) { $argsRuiki += '--verify-baseline' }
    if ($NoModel) { $argsRuiki += '--no-model' }
    & $exe @argsRuiki
    $exitCode = $LASTEXITCODE
} finally { Pop-Location }
exit $exitCode
