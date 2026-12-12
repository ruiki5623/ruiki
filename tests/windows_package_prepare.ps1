param(
    [Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Commit,
    [Parameter(Mandatory=$true)][string]$Destination
)
$ErrorActionPreference = 'Stop'
$prepare = Join-Path (Split-Path -Parent $PSScriptRoot) 'Prepare-Ruiki.ps1'
function Expect-Refusal([string]$Code, [scriptblock]$Action) {
    try { & $Action } catch {
        if ($_.Exception.Message -eq $Code) { return }
        throw
    }
    throw "Expected refusal: $Code"
}
$testRoot = Join-Path ([IO.Path]::GetDirectoryName($Destination)) ('Ruiki prep fixtures ' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($testRoot)
try {
    $badDest = Join-Path $testRoot 'not published'
    Expect-Refusal 'COMMIT_MISMATCH' { & $prepare -Bundle $Bundle -Commit ('0' * 40) -Destination $badDest }
    if (Test-Path -LiteralPath $badDest) { throw 'Wrong commit created a destination' }

    $badBundle = Join-Path $testRoot 'bad bundle'
    [void][IO.Directory]::CreateDirectory($badBundle)
    $bad = Get-Content -LiteralPath (Join-Path $Bundle 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $bad.sha256 = '0' * 64
    $bad | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $badBundle 'manifest.json') -Encoding UTF8
    Copy-Item -LiteralPath (Join-Path $Bundle 'Ruiki-product-candidate.zip') -Destination $badBundle
    Expect-Refusal 'ZIP_DIGEST_MISMATCH' { & $prepare -Bundle $badBundle -Commit $Commit -Destination $badDest }
    if ((Test-Path -LiteralPath $badDest) -or @(Get-ChildItem -LiteralPath $testRoot -Filter '.ruiki-prepare-*' -Force).Count) {
        throw 'Bad digest left a published directory or private scratch'
    }

    $existing = Join-Path $testRoot 'existing candidate'
    [void][IO.Directory]::CreateDirectory($existing)
    $marker = Join-Path $existing 'keep.txt'
    Set-Content -LiteralPath $marker -Value 'unchanged'
    Expect-Refusal 'DESTINATION_EXISTS' { & $prepare -Bundle $Bundle -Commit $Commit -Destination $existing }
    if ((Get-Content -LiteralPath $marker) -ne 'unchanged' -or @(Get-ChildItem -LiteralPath $existing -Force).Count -ne 1) {
        throw 'Existing candidate was modified'
    }

    $published = & $prepare -Bundle $Bundle -Commit $Commit -Destination $Destination
    if ($published -ne $Destination -or -not (Test-Path -LiteralPath (Join-Path $published 'Start-Ruiki.ps1') -PathType Leaf)) {
        throw 'Candidate was not staged at the chosen destination'
    }
    Write-Host 'Package prep: exact commit/hash, wrong commit/hash refused, previous folder preserved'
} finally {
    Remove-Item -LiteralPath $testRoot -Force -Recurse -ErrorAction SilentlyContinue
}
