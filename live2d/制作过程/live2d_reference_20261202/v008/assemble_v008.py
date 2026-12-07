from pathlib import Path
from shutil import copyfile
import hashlib,json

root=Path(__file__).resolve().parent
old=root/"hip/layers"
rear=root/"rear"
dst=root/"source"
dst.mkdir(exist_ok=True)
base=json.loads((old/"layers.json").read_text("utf8"))
replacement=json.loads((rear/"rear_rim_v008.json").read_text("utf8"))["replacement"]
audit=json.loads((root/"hip/registration_audit.json").read_text("utf8"))
assert audit["model_label"]=="gpt-image-2" and audit["direct_registered_model_px"]>14000
assert audit["static_pelvis_alpha_same"] and audit["lift_pelvis_alpha_same"]
for i,item in enumerate(base["layers"]):
    source=old
    if item["id"]=="skirt_lace_back":
        item=base["layers"][i]=dict(replacement)
        item["use_revised_rear_lining"]=True
        source=rear
    if item["id"]=="pelvis":
        item["image2_panel"]="gpt-image-2"
        item["name"]="臀部｜Image 2 内搭"
        item["lift_rgb_sha256"]=audit["new_pelvis_lift_sha256"]
    assert item["order"]==i
    copyfile(source/item["file"],dst/item["file"])
base["texture_treatment"]="V008 left rear lining rounded and the existing fitted pelvis shape retextured from GPT Image 2."
target=dst/"layers.json"
target.write_text(json.dumps(base,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(hashlib.sha256(target.read_bytes()).hexdigest())
