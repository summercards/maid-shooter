param(
    [Parameter(Mandatory)]
    [string]$Reference,
    [Parameter(Mandatory)]
    [string]$HipId,
    [string]$LiftFrame,
    [string]$ManifestOverride,
    [string]$StagingOverride
)

$ErrorActionPreference = 'Stop'
$workRoot = Split-Path -Parent $PSScriptRoot
$baselineManifest = Join-Path $PSScriptRoot 'layers/layers.json'
$highManifest = Join-Path $PSScriptRoot 'high_lift_source/layers/layers.json'
$staging = Join-Path $PSScriptRoot 'high_lift_source/interchange'
if ($ManifestOverride) { $highManifest = $ManifestOverride }
if ($StagingOverride) { $staging = $StagingOverride }
$psdFile = Join-Path $staging 'live2d_reference_import_v006.psd'
$validationFile = Join-Path $staging 'psd_validation.json'
$layerSheet = Join-Path $staging 'layer_breakdown.png'
$hipSheet = Join-Path $staging 'hip_underlayer_1to1.png'
$hipReport = Join-Path $staging 'hip_underlayer_1to1.json'
$manifestHash = (Get-FileHash -LiteralPath $highManifest -Algorithm SHA256).Hash.ToLowerInvariant()

& py -3.14 (Join-Path $workRoot 'export_cubism_layers.py') $highManifest --psd $psdFile --sheet $layerSheet --report $validationFile --reference $Reference
if ($LASTEXITCODE -ne 0) { throw "PSD export or readback failed with exit $LASTEXITCODE" }

$rawDecoder = & py -3.14 (Join-Path $workRoot 'check_psd_channels.py') $psdFile $highManifest
if ($LASTEXITCODE -ne 0) { throw "Independent PSD layer verification failed with exit $LASTEXITCODE" }

$agReopen = & node (Join-Path $workRoot 'v002/verify_psd_reopen.cjs') $psdFile $highManifest
if ($LASTEXITCODE -ne 0) { throw "ag-psd reopen failed with exit $LASTEXITCODE" }

$proofOptions = @($baselineManifest, $highManifest, '--hip-id', $HipId, '--sheet', $hipSheet, '--report', $hipReport)
if ($LiftFrame) { $proofOptions += @('--lift-frame', $LiftFrame) }
& py -3.14 (Join-Path $PSScriptRoot 'hip_underlayer_proof.py') @proofOptions
if ($LASTEXITCODE -ne 0) { throw "Garment seam proof failed with exit $LASTEXITCODE" }

$currentManifestHash = (Get-FileHash -LiteralPath $highManifest -Algorithm SHA256).Hash.ToLowerInvariant()
if ($currentManifestHash -ne $manifestHash) { throw 'The layer manifest changed during PSD verification' }
$report = Get-Content -Raw -LiteralPath $validationFile | ConvertFrom-Json -AsHashtable
$report['independent_layer_check'] = $rawDecoder | ConvertFrom-Json -AsHashtable
$report['ag_psd_reopen'] = $agReopen | ConvertFrom-Json -AsHashtable
$report['layer_manifest_sha256'] = $manifestHash
$report['psd_sha256'] = (Get-FileHash -LiteralPath $psdFile -Algorithm SHA256).Hash.ToLowerInvariant()
$report['hip_layer_id'] = $HipId
$report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $validationFile -Encoding UTF8NoBOM
Get-Item -LiteralPath $psdFile,$layerSheet,$hipSheet,$validationFile,$hipReport | Select-Object Name,Length
Write-Output $report['psd_sha256']
Write-Output $report['layer_manifest_sha256']
