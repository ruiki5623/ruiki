[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Commit,
    [Parameter(Mandatory=$true)][string]$Destination
)
$ErrorActionPreference = 'Stop'
if ($Commit -cnotmatch '\A[0-9a-f]{40}\z') { throw 'EXPECTED_FULL_COMMIT_REQUIRED' }
$bundleDir = Get-Item -LiteralPath $Bundle
if ($bundleDir.PSProvider.Name -ne 'FileSystem' -or -not $bundleDir.PSIsContainer) {
    throw 'BUNDLE_DIRECTORY_REQUIRED'
}
$manifestPath = Join-Path $bundleDir.FullName 'manifest.json'
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.commit -cne $Commit) { throw 'COMMIT_MISMATCH' }
if ($manifest.file -cne 'Ruiki-product-candidate.zip' -or
    $manifest.packaging -cne 'SOURCE_ONLY' -or
    $manifest.sha256 -cnotmatch '\A[0-9a-f]{64}\z') { throw 'INVALID_PACKAGE_MANIFEST' }
# An explicit absolute drive path keeps this independent of PowerShell's current provider.
if ($Destination -notmatch '\A[A-Za-z]:[\\/]') { throw 'ABSOLUTE_DRIVE_DESTINATION_REQUIRED' }
$target = [IO.Path]::GetFullPath($Destination).TrimEnd([char[]]@('\','/'))
if ($target.Length -le 2) { throw 'NEW_DESTINATION_REQUIRED' }
$parent = [IO.Path]::GetDirectoryName($target)
if (-not (Test-Path -LiteralPath $parent -PathType Container)) { throw 'DESTINATION_PARENT_REQUIRED' }
if (Test-Path -LiteralPath $target) { throw 'DESTINATION_EXISTS' }

$archive = Join-Path $bundleDir.FullName 'Ruiki-product-candidate.zip'
$scratch = Join-Path $parent ('.ruiki-prepare-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($scratch)
try {
    # Hash the same local copy that will be extracted, not the source path twice.
    $copy = Join-Path $scratch 'candidate.zip'
    [IO.File]::Copy($archive, $copy, $false)
    $actual = (Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -cne $manifest.sha256) { throw 'ZIP_DIGEST_MISMATCH' }
    $ready = Join-Path $scratch 'ready'
    Expand-Archive -LiteralPath $copy -DestinationPath $ready
    foreach ($file in @('Start-Ruiki.ps1','ruiki/product.py','docs/R27-WINDOWS-HANDOFF.md')) {
        if (-not (Test-Path -LiteralPath (Join-Path $ready $file) -PathType Leaf)) {
            throw "CANDIDATE_FILE_MISSING: $file"
        }
    }
    # Same-volume publish refuses an existing destination, including a late arrival.
    [IO.Directory]::Move($ready, $target)
    Write-Output $target
} finally {
    Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue
}
