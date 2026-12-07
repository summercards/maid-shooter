param(
    [Parameter(Mandatory)]
    [string]$Reference
)

$ErrorActionPreference = 'Stop'
$workRoot = Split-Path -Parent $PSScriptRoot
$v2Manifest = Join-Path $workRoot 'v002/layers/layers.json'
$v3Manifest = Join-Path $PSScriptRoot 'layers/layers.json'
$psdFile = Join-Path $PSScriptRoot 'live2d_reference_import_v003.psd'
$validationFile = Join-Path $PSScriptRoot 'psd_validation.json'
$layerSheet = Join-Path $PSScriptRoot 'layer_breakdown.png'
$skirtSheet = Join-Path $PSScriptRoot 'skirt_cutouts_1to1.png'
$skirtReport = Join-Path $PSScriptRoot 'skirt_cutouts_1to1.json'
$manifestHash = (Get-FileHash -LiteralPath $v3Manifest -Algorithm SHA256).Hash.ToLowerInvariant()

& py -3.14 (Join-Path $workRoot 'export_cubism_layers.py') $v3Manifest --psd $psdFile --sheet $layerSheet --report $validationFile --reference $Reference
if ($LASTEXITCODE -ne 0) { throw "PSD export or readback failed with exit $LASTEXITCODE" }

$rawDecoder = & py -3.14 (Join-Path $workRoot 'check_psd_channels.py') $psdFile $v3Manifest
if ($LASTEXITCODE -ne 0) { throw "Independent PSD layer verification failed with exit $LASTEXITCODE" }

$agReopen = & node (Join-Path $workRoot 'v002/verify_psd_reopen.cjs') $psdFile $v3Manifest
if ($LASTEXITCODE -ne 0) { throw "ag-psd reopen failed with exit $LASTEXITCODE" }

& py -3.14 (Join-Path $PSScriptRoot 'skirt_proof.py') $v2Manifest $v3Manifest --reference $Reference --sheet $skirtSheet --report $skirtReport
if ($LASTEXITCODE -ne 0) { throw "Garment proof rendering failed with exit $LASTEXITCODE" }

$currentManifestHash = (Get-FileHash -LiteralPath $v3Manifest -Algorithm SHA256).Hash.ToLowerInvariant()
if ($currentManifestHash -ne $manifestHash) { throw 'The layer manifest changed during PSD verification' }
$report = Get-Content -Raw -LiteralPath $validationFile | ConvertFrom-Json -AsHashtable
$report['independent_layer_check'] = $rawDecoder | ConvertFrom-Json -AsHashtable
$report['ag_psd_reopen'] = $agReopen | ConvertFrom-Json -AsHashtable
$report['layer_manifest_sha256'] = $manifestHash
$report['psd_sha256'] = (Get-FileHash -LiteralPath $psdFile -Algorithm SHA256).Hash.ToLowerInvariant()
$report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $validationFile -Encoding UTF8NoBOM
Get-Item -LiteralPath $psdFile,$layerSheet,$skirtSheet,$validationFile,$skirtReport | Select-Object Name,Length
Write-Output $report['psd_sha256']
Write-Output $report['layer_manifest_sha256']
