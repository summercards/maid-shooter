from hashlib import sha256
import json
import os
from pathlib import Path
import shutil

work = Path(__file__).resolve().parent
repo = work.parents[2] / "ShellStorm2"
asset_dir = repo / "art_source" / "characters" / "live2d_reference_study"
archive = repo.parent / "ShellStorm2-backup" / "2026-12-02_live2d_reference_v003" / "original_tree" / asset_dir.relative_to(repo)
asset_dir = asset_dir.resolve()
archive = archive.resolve()
assert asset_dir.is_relative_to(repo.resolve() / "art_source" / "characters")
assert archive.is_relative_to(repo.parent.resolve() / "ShellStorm2-backup" / "2026-12-02_live2d_reference_v003")

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

manifest_sha = digest(work / "layers/layers.json")
check = json.loads((work / "psd_validation.json").read_text("utf-8-sig"))
qa = json.loads((work / "blender_qa_v003.json").read_text("utf-8-sig"))
assert manifest_sha == check["layer_manifest_sha256"] == "b386ebb57a3f08ac81d5bd7b06fc43088c474a8e278eadef27890dd92640fdf4"
assert (check["layers"], qa["parts"], qa["connected_disks"], qa["packed_textures"]) == (26,26,26,26)
assert qa["inverted_triangles"] == 0
assert qa["frame_count"] == 97 and all(m["foot"] == 0 for m in qa["support_px"].values())
staged = {
    "live2d_reference_puppet_v003.blend": work / "puppet_candidate.blend",
    "live2d_reference_import_v003.psd": work / "live2d_reference_import_v003.psd",
}
assert digest(staged["live2d_reference_import_v003.psd"]) == check["psd_sha256"]
assert check["psd_sha256"] == "4134427e5f5795a255b7564f86fc17e97a55457cb20c6a0169507424549f2cbf"
verified_v2 = {
    "live2d_reference_puppet_v002.blend": "8ced5e55506dc256eeb9ba615b2f85b1e9df99db06e4f7a91bf73ebb7368b565",
    "live2d_reference_import_v002.psd": "d06f59a7850c4d9d021de6fab6f233e669686caba35dd47e27274592139be186",
}
for name, expected in verified_v2.items():
    assert not (archive / name).exists()
    assert digest(asset_dir / name) == expected, f"Previous deliverable changed: {name}"
for name, source in staged.items():
    assert source.is_file() and not (asset_dir / name).exists()
archive.mkdir(parents=True, exist_ok=True)
migrated, installed = [], []
try:
    for name, source in staged.items():
        target = asset_dir / name
        with target.open("xb") as handle:
            installed.append(target)
            with source.open("rb") as handle_source:
                shutil.copyfileobj(handle_source,handle)
        assert digest(target) == digest(source)
    for name in verified_v2:
        source, target = asset_dir / name, archive / name
        os.rename(source, target)
        migrated.append((source,target))
        assert digest(target) == verified_v2[name]
except BaseException:
    for source,target in reversed(migrated):
        os.rename(target,source)
    for target in installed:
        target.unlink()
    raise
for target in installed:
    print(target, digest(target))
print("V2_ARCHIVED", archive)

