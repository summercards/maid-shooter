"""Assemble contiguous drawing order from the source-still restoration and the far-side lining."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copyfile
from restore_mount import restore_mount

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--draft",action="store_true")
args=parser.parse_args()
v6=root.parent/"v006/final_layers/layers"
hips=root/"hip_refine_source_seam/layers"
rear=root/"rear"
target=root/("source_draft" if args.draft else "source")
target.mkdir(exist_ok=True)
baseline=json.loads((v6/"layers.json").read_text(encoding="utf-8"))
hiprows={r["id"]:r for r in json.loads((hips/"layers.json").read_text(encoding="utf-8"))["layers"]}
rearrows={r["id"]:r for r in json.loads((rear/"rear_entries.json").read_text(encoding="utf-8"))["layers"]}
replacements={key: (hips,hiprows[key]) for key in ("pelvis","leg_left","leg_right","skirt_lace","skirt_front")}
replacements.update({key:(rear,row) for key,row in rearrows.items()})
row_names={"skirt_front":"裙摆｜酒红前摆","skirt_lace":"裙摆｜浅色前衬","skirt_edge":"裙摆｜右侧滚边"}
old_order = [r for r in baseline["layers"] if r["id"]!="pelvis"]
pelvis = next(r for r in baseline["layers"] if r["id"]=="pelvis")
old_order.insert(next(i for i,r in enumerate(old_order) if r["id"]=="leg_left"),pelvis)
result = []
for row in old_order:
    if row["id"] == "skirt_back":
        section = [row, rearrows["skirt_lace_back"]]
    else:
        section = [row]
    for slot in section:
        key = slot["id"]
        src, new = replacements.get(key,(v6,slot))
        row = new.copy()
        row["order"]=len(result)
        row["name"]=row_names.get(key,row["name"])
        if key in ("leg_left","leg_right","skirt_front","skirt_lace","skirt_edge","skirt_back") and src != v6:
            row["replace_v006_raster"]=True
        copyfile(src / row["file"], target / row["file"])
        if key == "torso": restore_mount(target,row)
        result.append(row)

assert len(result) == 27
baseline["layers"] = result
baseline["texture_treatment"]="V007 preserves original visible garment pixels, extends the same design with registered high-lift pixels, layers red and light fabrics on both sides of the body."
manifest=target/"layers.json"
manifest.write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(manifest,hashlib.sha256(manifest.read_bytes()).hexdigest())

