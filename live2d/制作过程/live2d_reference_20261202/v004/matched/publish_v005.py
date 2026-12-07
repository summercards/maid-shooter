from hashlib import sha256
import json
from pathlib import Path
import shutil

root=Path(__file__).resolve().parent
repo=root.parents[3]/"ShellStorm2"
asset=repo/"art_source/characters/live2d_reference_study"
names={
    "live2d_reference_puppet_v005.blend":"puppet_candidate.blend",
    "live2d_reference_import_v005.psd":"live2d_reference_import_v005.psd",
}
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def load(name):
    return json.loads((root/name).read_text("utf-8-sig"))
check=load("blender_qa_v005.json")
psd=load("psd_validation.json")
compare=load("benchmark_v005.json")["comparison"]
ref=root.parent/"wide_sway_trial/layers/layers.json"
assert digest(ref)==check["manifest_sha256"]==psd["layer_manifest_sha256"]
assert digest(root/names["live2d_reference_import_v005.psd"])==psd["psd_sha256"]
assert check["seam_px"] == 0. and check["inverted_triangles"]==0 and check["idle_support_max_px"]==0.
assert all(m["shoe_px"]==0. for m in check["support_px"].values())
assert compare["outer_skirt_left"]["candidate_peak_frame"]==5
assert compare["near_elbow"]["candidate_peak_frame"]==3
assert compare["head_crown"]["candidate_peak_frame"]==7
assert all(.9<=m["fraction_of_source"]<=1.10 for m in compare.values())
for name, stage in names.items():
    target=asset/name
    if not target.exists():
        with target.open("xb") as file,(root/stage).open("rb") as src:
            shutil.copyfileobj(src,file)
    assert digest(target)==digest(root/stage)
    print(str(target),digest(target))

