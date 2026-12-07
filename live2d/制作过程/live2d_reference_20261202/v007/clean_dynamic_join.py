"""Uncover the source-registered continuous garment when the old hem lifts."""
from pathlib import Path
import json
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy import ndimage as ndi

donor_script=root/"hip/restore_original_underlayer.py"
refs=[
    r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-5c4984e4-131f-43ee-ae4c-4d24e81e64fc.png",
    r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-e0d81ac2-f679-4aa6-98fd-3ca3ff2e4bf6.png",
]
head=donor_script.read_text(encoding="utf-8-sig").split("order=list(rows)")[0]
assert 'wides' in head and 'Image.fromarray(small).save(' not in head
previous=sys.argv
sys.argv=[str(donor_script),*refs]
scope={"__file__":str(donor_script)}
exec(compile(head,str(donor_script),"exec"),scope)
sys.argv=previous
want=scope["wides"]
color=np.zeros_like(scope["color"],dtype=np.uint8)
dl,dt,dr,db=scope["slab"]
color[dt:db,dl:dr]=np.clip(np.rint(scope["fit"]),0,255).astype(np.uint8)
out=root/"lift_rasters"
source=root/"source"
data=json.loads((source/"layers.json").read_text("utf-8"))
rows={it["id"]:it for it in data["layers"]}
row=rows["pelvis"]
l,t,r,b=row["bbox"]
part=np.zeros((b-t,r-l,4),np.uint8)
part[:,:,:3]=color[t:b,l:r]
part[:,:,3]=np.rint(want[t:b,l:r]*255).astype(np.uint8)
Image.fromarray(part).save(out/"pelvis_lift.png")
rest=np.asarray(Image.open(source/row["file"]).convert("RGBA"))
shape=part.copy()
shape[:,:,3]=np.maximum(part[:,:,3],rest[:,:,3])
Image.fromarray(shape).save(source/"pelvis_contour_union_v007.png")
adjusted=json.loads(json.dumps(data))
for item in adjusted["layers"]:
    if item["id"]=="pelvis":
        item["file"]="pelvis_contour_union_v007.png"
(source/"topology_inputs.json").write_text(json.dumps(adjusted),encoding="utf8")

# Behind the actual pants hem a 1–2 px overlap prevents paper cut gaps. A
# narrow band immediately under the closed outline fills old antialias holes.
film=np.clip((want-.60)/.39,0,1)
outside=ndi.distance_transform_edt(want<.70)
check={}
old_v6=root.parent/"v006/final_layers/layers"
old_rows={it["id"]:it for it in json.loads((old_v6/"layers.json").read_text(encoding="utf8"))["layers"]}
for name in ("leg_left","leg_right"):
    image=out/f"{name}_lift.png"
    color0=out/f"{name}_rgb_artist.png"
    if not color0.exists():
        color0.write_bytes(image.read_bytes())
    a=np.array(Image.open(color0).convert("RGBA"))
    old=old_rows[name]
    packed=np.array(Image.open(old_v6/old["file"]).convert("RGBA"))
    base=np.zeros((941,1672,4),np.uint8)
    bl,bt,br,bb=old["bbox"]
    base[bt:bb,bl:br]=packed
    l,t,r,b=rows[name]["bbox"]
    before=a.copy()
    local=film[t:b,l:r]
    missing=outside[t:b,l:r]
    donor_px=np.asarray(base[t:b,l:r])
    vertical=np.arange(t,b)[:,None]
    fill=(a[:,:,3]<222)&(missing<=9)&(vertical<348)&(vertical>227)&(donor_px[:,:,3]>=228)
    valid=before[:,:,3]>=225
    inds=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    a[fill,:3]=before[inds[0][fill],inds[1][fill],:3]
    a[fill,3]=donor_px[fill,3]
    a[:,:,3]=np.rint(a[:,:,3].astype(float)*(1-local)).astype(np.uint8)
    assert np.array_equal(a[max(408-t,0):],before[max(408-t,0):])
    Image.fromarray(a).save(image)
    check[name]={"new_skin_margin_texels":int(fill.sum()),"shifted_hem_alpha_px":
                 int(np.count_nonzero(before[:,:,3]!=a[:,:,3]))}
print(json.dumps(check))
(out/"lift_hem_alpha.json").write_text(json.dumps(check,indent=2),encoding="utf8")

