from pathlib import Path
import json,hashlib,sys
root=Path(__file__).parent
work=root.parent.parent
sys.path.insert(0,str(work/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
oldfolder=work/"layers"
v9=work/"v009/source"
old_manifest=json.loads((oldfolder/"layers.json").read_text(encoding="utf-8"))
d=json.loads((v9/"layers.json").read_text(encoding="utf-8"))
find=lambda j,i:next(s for s in j["layers"] if s["id"]==i)
s=find(old_manifest,"pelvis")
n=find(d,"pelvis")
l,t,r,b=n["bbox"]
x,y,a,z=s["bbox"]
original=Image.open(oldfolder/s["file"]).convert("RGBA")
view=Image.new("RGBA",(r-l,b-t))
assert original.size==(a-x,z-y)
view.paste(original,(x-l,y-t))
old=np.asarray(view)
assert np.array_equal(old[y-t:z-t,x-l:a-l],np.asarray(original))
dest=root/"pelvis_original_v001_fixed.png"
view.save(dest)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

# Optional compatibility only: the late thigh mattes were eroded to fit a
# wider V007/V009 undergarment. Restore the existing source leg alpha where
# that old cut is outside the real V001 garment, leaving both ends and their
# geometry in the exact same world-space coordinate system.
w,h=d["canvas"]
prev=np.zeros((h,w),np.uint8)
old_alpha=np.zeros((h,w),np.uint8)
prev[t:b,l:r]=np.asarray(Image.open(v9/n["file"]))[...,3]
old_alpha[y:z,x:a]=np.asarray(original)[...,3]
counts={}
for k in ("leg_left","leg_right"):
    row=find(d,k)
    u,v,p,q=row["bbox"]
    artist_base=np.asarray(Image.open(root/(k+"_cleaned_base.png")).convert("RGBA"))
    painter=np.asarray(Image.open(root/(k+"_cleaned_lift.png")).convert("RGBA")).copy()
    # Re-add only a pixel the previous large garment genuinely occluded.
    D=(prev[v:q,u:p]>150)&(old_alpha[v:q,u:p]<160)&(painter[...,3]<artist_base[...,3])
    D&=np.arange(v,q)[:,None]<408
    painter[D,3]=artist_base[D,3]
    sub=root/(k+"_cleaned_lift_original_hips_alpha.png")
    Image.fromarray(painter).save(sub)
    counts[k]={"lift_skin_fill_px":int(D.sum()),"file":sub.name,"sha256":digest(sub)}
report={
    "origin":str(oldfolder/s["file"]),"origin_sha256":digest(oldfolder/s["file"]),
    "origin_bbox":s["bbox"],"modern_bbox":n["bbox"],
    "crop_embedded_byte_exact":True,"placed_sha256":digest(dest),"optional_leg_alpha_compatibility":counts}
(root/"original_pelvis_compatibility.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False))

