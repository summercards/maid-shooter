"""Assemble exactly matched layer canvases and the original underwear texture."""
import argparse
from pathlib import Path
from shutil import copyfile
import hashlib
import json
root=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument("--stage",action="store_true")
args=cli.parse_args()
prior=root.parent/"v009/source"
t=root/"thigh/final"
gen=root/"image2"
out=root/("source_stage" if args.stage else "source")
out.mkdir(exist_ok=True)
m=json.loads((prior/"layers.json").read_text("utf8"))
for row in m["layers"]:
    layer=row["id"]
    image=prior/row["file"]
    if layer in {"leg_left","leg_right"}:
        image=t/f"{layer}_final_base.png"
        lift=t/f"{layer}_final_lift.png"
        row["v010_lift_alpha"]=lift.name
        copyfile(lift,out/lift.name)
        row["v010_lift_alpha_sha256"]=hashlib.sha256(lift.read_bytes()).hexdigest()
    if layer=="pelvis":
        image=t/"pelvis_original_v001_cloth_alpha.png"
        row["name"]="臀部｜最早原画内搭"
        row["material_role"]="V001 original garment RGB padded into the existing UV envelope; traced alpha omits the old baked skin."
        row.pop("image2_panel",None)
        row.pop("static_image_sha256",None)
    if layer=="skirt_lace" and not args.stage:
        image=gen/"skirt_lace_image2_clean.png"
        row["model"]="gpt-image-2"
        row["material_role"]="Continuously redrawn front lining, retargeted to the original crop."
    row["file"]=image.name
    if image.parent!=prior:row["v010_texture"]=True
    copyfile(image,out/image.name)
    row["texture_sha256"]=hashlib.sha256(image.read_bytes()).hexdigest()
m["texture_treatment"]="V010 fold chains and permanently cleaned thigh shading; original V001 pelvis; front petticoat redrawn with Image 2."
p=out/"layers.json"
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())


