from hashlib import sha256
import json
from pathlib import Path
import shutil

work=Path(__file__).resolve().parent
repo=work.parents[2]/"ShellStorm2"
asset=repo/"art_source/characters/live2d_reference_study"
backup=repo.parent/"ShellStorm2-backup/2026-12-02_live2d_reference_v004/before_edits/art_source/characters/live2d_reference_study"
assert asset.resolve().is_relative_to(repo.resolve()/"art_source")
psd_name="live2d_reference_import_v004.psd"
report=json.loads((work/"psd_validation.json").read_text("utf-8-sig"))
def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()
assert hash_file(work/"layers/layers.json")==report["layer_manifest_sha256"]=="6c00487ef9bdf7a56511ced0bb25185e2d1812ababcdc99836c32b03172e2292"
assert hash_file(work/psd_name)==report["psd_sha256"]=="1ab5b2921d2a39d186fdcf8e16fc06d2b565464ec674adf1a89dce9a4a3290bc"
assert (asset/"live2d_reference_puppet_v004.blend").is_file()
backup.mkdir(parents=True,exist_ok=True)
for filename in ("live2d_reference_puppet_v003.blend","live2d_reference_import_v003.psd"):
    previous=asset/filename
    snapshot=backup/filename
    if not snapshot.exists():
        shutil.copy2(previous,snapshot)
    assert hash_file(previous)==hash_file(snapshot)
target=asset/psd_name
if not target.exists():
    with target.open("xb") as out,(work/psd_name).open("rb") as source:
        shutil.copyfileobj(source,out)
assert hash_file(target)==report["psd_sha256"]
print("V4 PSD",str(target),hash_file(target))
print("V3 disk snapshots preserved",str(backup))

