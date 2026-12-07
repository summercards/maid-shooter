"""Optional concealed seam cleanup for the amplified rear-view sway."""
from pathlib import Path
import sys
p=Path(__file__).parent
sys.path.insert(0,str(p.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy import ndimage as ndi
import hashlib
import json
import shutil

source=p/"layers"
smooth="--smooth" in sys.argv
dest=p/("wide_sway_trial_smooth" if smooth else "wide_sway_trial")/"layers"
dest.mkdir(parents=True,exist_ok=True)
manifest=json.loads((source/"layers.json").read_text(encoding="utf-8"))
items={r["id"]:r for r in manifest["layers"]}
W,H=manifest["canvas"]
Y,X=np.ogrid[:H,:W]
data={}
for name,row in items.items():
    l,t,r,b=row["bbox"]
    img=np.zeros((H,W,4),np.uint8)
    img[t:b,l:r]=np.asarray(Image.open(source/row["file"]).convert("RGBA"))
    data[name]=img
prior={name:im.copy() for name,im in data.items() if name in {"leg_left","torso","skirt_back"}}

def higher_cover(part,names=None):
    order=items[part]["order"]
    inputs=names or (name for name,r in items.items() if r["order"]>order)
    mask=np.zeros((H,W),bool)
    for name in inputs:
        mask|=data[name][...,3]==255
    return mask

# Small detached right-hip pixels from V3 belonged to another limb entirely.
left=data["leg_left"]
cs,n=ndi.label(left[...,3]>=72,structure=np.ones((3,3),bool))
sizes=np.bincount(cs.ravel())
sizes[0]=0
detached=(cs!=0)&(cs!=sizes.argmax())&(X>=780)&(X<=808)&(Y>=305)&(Y<=345)
detached=ndi.binary_dilation(detached,iterations=1)&higher_cover("leg_left")
left[detached]=0
# Strip the exposed, serrated ArtMesh ribbon on the far side of the left
# thigh. A single fit follows the true original skin silhouette from the
# rear reference. Where the reference already exposed the trim, dark cloth
# will pick up the narrow off-shape pieces instead of peach fragments.
edge=np.interp(np.arange(H),
    [242,258,270,286,301,318,334,349,364,381],
    [684,685,683,677,673,667,664,661,657,654])[:,None]

if smooth:
    choice=np.interp(np.arange(H),
        [213,221,231,241,252,268,285,301,318,334,349,363,381],
        [725,703,694,686,684,683,678,673,667,664,661,657,654])[:,None]
    wrong=(X<choice-.40)&(Y>212)&(Y<365)&(X>622)&(left[...,3]>0)
else:
    wrong=(X<edge-.1)&(Y>255)&(Y<363)&(X>622)&(left[...,3]>0)
hidden=wrong&higher_cover("leg_left",("skirt_lace","skirt_front","skirt_edge","skirt_bow"))
visible=wrong&~hidden
left[wrong]=0
if smooth:
    # Feather the new curved, normally hidden skin edge. Do not erase
    # pixels around the visible planted leg or the historical cut tips.
    roll=(X>=choice-.40)&(X<choice+1.20)&(Y>213)&(Y<362)&higher_cover("leg_left")
    factor=np.clip((X-choice+.4)/1.6,0,1)
    left[roll,3]=np.uint8(np.round(left[roll,3]*factor[roll]))

back=data["skirt_back"]
paintable=(visible)&(back[...,3]==0)
eligible=(back[...,3]>225)&(back[...,0]<129)
ix=ndi.distance_transform_edt(~eligible,return_distances=False,return_indices=True)
back[paintable,:3]=back[ix[0][paintable],ix[1][paintable],:3]
back[paintable,3]=prior["leg_left"][paintable,3]
# The few opaque pixels that had been under the old, torn profile now get
# matching skin from the upper-leg surface, without extending the body edge.
repair=ndi.binary_fill_holes(left[...,3]>150)&(left[...,3]<150)
repair&=(X>=edge)&(X<edge+27)&(Y>263)&(Y<356)&higher_cover("leg_left")
valid=(left[...,3]>=240)&(left[...,0]>166)&(left[...,1]>113)&(
      left[...,0].astype(np.int16)>left[...,2].astype(np.int16)+22)
ix=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
left[repair,:3]=left[ix[0][repair],ix[1][repair],:3]
left[repair,3]=255
# The separate pale slash in the moving right roll was copied into the torso
# underpaint. Paint from the neighboring maroon garment only where covered
# in the original pose. The visible shoulder strap stays completely intact.
torso=data["torso"]
R,G,B=torso[...,:3].astype(np.int16).transpose(2,0,1)
roll_cover=higher_cover("torso",("skirt_front","skirt_edge","skirt_bow"))
strip=(X>929)&(X<956)&(Y>218)&(Y<303)
contamination=strip&roll_cover&(((R>172)&(G>118)&(B>104))|((torso[...,3]<96)&(Y<280)))
eligible=(X>=933)&(X<972)&(Y>=232)&(Y<316)&(R>=71)&(R<=155)&(G<87)&(B<104)&(torso[...,3]>233)
ix=ndi.distance_transform_edt(~eligible,return_distances=False,return_indices=True)
color=ndi.gaussian_filter(torso[ix[0],ix[1],:3].astype(np.float32),(3.,3.,0))
torso[contamination,:3]=np.uint8(np.clip(np.round(color[contamination]),0,255))
torso[contamination,3]=255

out=Image.new("RGBA",(W,H))
stats={}
for name,row in items.items():
    oldpath=source/row["file"]
    newpath=dest/row["file"]
    if name in prior:
        im=data[name]
        out.alpha_composite(Image.fromarray(im))
        y,x=np.nonzero(im[...,3]>0)
        box=(max(int(x.min())-4,0),max(int(y.min())-4,0),min(int(x.max())+5,W),min(int(y.max())+5,H))
        l,t,r,b=box
        patch=im[t:b,l:r].copy()
        positive=patch[...,3]>0
        expand=(~positive)&(ndi.distance_transform_edt(~positive)<=3)
        ix=ndi.distance_transform_edt(~positive,return_distances=False,return_indices=True)
        patch[expand,:3]=patch[ix[0][expand],ix[1][expand],:3]
        Image.fromarray(patch).save(newpath)
        row["bbox"]=list(box)
        stats[name]=int(np.any(im!=prior[name],axis=2).sum())
    else:
        shutil.copy2(oldpath,newpath)
        out.alpha_composite(Image.fromarray(data[name]))
manifest["texture_treatment"]+="; optional amplified-sway seam reinforcement"
(dest/"layers.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
old=np.asarray(Image.open(p/"layers_composite.png").convert("RGBA"),np.int16)
now=np.asarray(out,np.int16)
diff=np.abs(now-old)
out.save(dest.parent/"layers_composite.png")
stats.update(detached_wrong_leg=int(detached.sum()),removed_left_transparent_spikes=int(wrong.sum()),
    formerly_visible_shards=int(visible.sum()),filled_skin_slivers=int(repair.sum()),
    old_right_roll_contamination_patched=int(contamination.sum()),
    rest_changed_px=int((diff.max(axis=2)>0).sum()),rest_changed_gt_16_px=int((diff.max(axis=2)>16).sum()),
    rest_alpha_iou=float(((old[...,3]>=128)&(now[...,3]>=128)).sum()/((old[...,3]>=128)|(now[...,3]>=128)).sum()),
    manifest_sha256=hashlib.sha256((dest/"layers.json").read_bytes()).hexdigest())
(dest.parent/"patch_report.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
print(json.dumps(stats,indent=2))

