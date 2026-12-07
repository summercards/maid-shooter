from pathlib import Path
from shutil import copyfile
import hashlib,json
root=Path(__file__).resolve().parent
old=root.parent/"v008/source"
out=root/"source"
out.mkdir(exist_ok=True)
m=json.loads((old/"layers.json").read_text("utf8"))
for entry in m["layers"]:
    source=old/entry["file"]
    if entry["id"]=="pelvis":
        source=root.parent/"v008/hip/lift_rasters/pelvis_lift.png"
        entry["file"]="03_pelvis_image2.png"
        entry["material_role"]="Single fixed gpt-image-2 RGBA atlas for all poses and the layered import."
        entry["static_image_sha256"]=hashlib.sha256(source.read_bytes()).hexdigest()
        entry.pop("lift_rgb_sha256",None)
    copyfile(source,out/entry["file"])
m["texture_treatment"]="V009 pelvis uses one fixed Image 2 RGBA sheet."
p=out/"layers.json"
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(hashlib.sha256(p.read_bytes()).hexdigest())
