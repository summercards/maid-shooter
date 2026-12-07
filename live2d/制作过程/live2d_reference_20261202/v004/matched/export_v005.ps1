param([Parameter(Mandatory)][string]$Reference)
$ErrorActionPreference='Stop'
$exe='C:/Users/zhuangmenghong/AppData/Local/Python/pythoncore-3.14-64/python.exe'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$manifest = Join-Path $PSScriptRoot '../wide_sway_trial/layers/layers.json'
$base = Join-Path $root 'v003/layers/layers.json'
$psd=Join-Path $PSScriptRoot 'live2d_reference_import_v005.psd'
$validation=Join-Path $PSScriptRoot 'psd_validation.json'
$hash=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
& $exe -I (Join-Path $root 'export_cubism_layers.py') $manifest --psd $psd --sheet (Join-Path $PSScriptRoot 'layer_breakdown.png') --report $validation --reference $Reference
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$raw=& $exe -I (Join-Path $root 'check_psd_channels.py') $psd $manifest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$ag=& node (Join-Path $root 'v002/verify_psd_reopen.cjs') $psd $manifest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $exe -I (Join-Path $root 'v003/skirt_proof.py') $base $manifest --reference $Reference --sheet (Join-Path $PSScriptRoot 'skirt_cutouts_1to1.png') --report (Join-Path $PSScriptRoot 'skirt_cutouts_1to1.json') --before-label '第三版' --after-label '第五版' --before-version 'v3' --after-version 'v5'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$info=Get-Content -Raw -Encoding UTF8 -LiteralPath $validation | ConvertFrom-Json -AsHashtable
$info['independent_layer_check']= $raw | ConvertFrom-Json -AsHashtable
$info['ag_psd_reopen']= $ag | ConvertFrom-Json -AsHashtable
$info['layer_manifest_sha256']=$hash
$info['psd_sha256']=(Get-FileHash -LiteralPath $psd -Algorithm SHA256).Hash.ToLowerInvariant()
$info | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $validation -Encoding UTF8NoBOM
$info['psd_sha256']

