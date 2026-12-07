param(
    [Parameter(Mandatory)]
    [string]$Reference,
    [ValidatePattern('^v\d{3}$')]
    [string]$Version = 'v007',
    [string]$ManifestOverride,
    [string]$StagingOverride
)

$ErrorActionPreference = 'Stop'
$workRoot = Split-Path -Parent $PSScriptRoot
$manifestPath = Join-Path $PSScriptRoot 'source/layers.json'
$staging = Join-Path $PSScriptRoot 'interchange'
if ($ManifestOverride) { $manifestPath = $ManifestOverride }
if ($StagingOverride) { $staging = $StagingOverride }
$psdFile = Join-Path $staging "live2d_reference_import_$Version.psd"
$validationFile = Join-Path $staging 'psd_validation.json'
$layerSheet = Join-Path $staging 'layer_breakdown.png'
$sourceHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()

& py -3.14 (Join-Path $workRoot 'export_cubism_layers.py') $manifestPath --psd $psdFile --sheet $layerSheet --report $validationFile --reference $Reference
if ($LASTEXITCODE -ne 0) { throw "PSD export or readback failed with exit $LASTEXITCODE" }

$rawDecoder = & py -3.14 (Join-Path $workRoot 'check_psd_channels.py') $psdFile $manifestPath
if ($LASTEXITCODE -ne 0) { throw "Independent PSD layer verification failed with exit $LASTEXITCODE" }

$agReopen = & node (Join-Path $workRoot 'v002/verify_psd_reopen.cjs') $psdFile $manifestPath
if ($LASTEXITCODE -ne 0) { throw "ag-psd reopen failed with exit $LASTEXITCODE" }

$finalHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($finalHash -ne $sourceHash) { throw 'The layer manifest changed during PSD verification' }
$report = Get-Content -Raw -LiteralPath $validationFile | ConvertFrom-Json -AsHashtable
$report['independent_layer_check'] = $rawDecoder | ConvertFrom-Json -AsHashtable
$report['ag_psd_reopen'] = $agReopen | ConvertFrom-Json -AsHashtable
$report['layer_manifest_sha256'] = $sourceHash
$report['psd_sha256'] = (Get-FileHash -LiteralPath $psdFile -Algorithm SHA256).Hash.ToLowerInvariant()
$parts = (Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json).layers
$sourceDirectory = Split-Path -Parent $manifestPath
$skirtTextures = @{}
foreach ($part in $parts) {
    if ($part.id -in @('pelvis','skirt_back','skirt_lace_back','skirt_tail_panel','skirt_front','skirt_lace')) {
        $skirtTextures[$part.id] = (Get-FileHash -LiteralPath (Join-Path $sourceDirectory $part.file) -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}
$report['relevant_source_png_sha256'] = $skirtTextures
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $validationFile -Encoding UTF8NoBOM
Get-Item -LiteralPath $psdFile,$layerSheet,$validationFile | Select-Object Name,Length
Write-Output $report['psd_sha256']
Write-Output $report['layer_manifest_sha256']
Write-Output ($skirtTextures | ConvertTo-Json -Compress)
