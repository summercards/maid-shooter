"""Keep each sprite fitted to the authored UVs and repair the thigh-side matte."""
from pathlib import Path
from shutil import copyfile
import json,hashlib,sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
import cv2
import numpy as np

base=root.parent/"v012/source"
manifest=json.loads((base/"layers.json").read_text("utf8"))
ret=root/"image2"
out=root/"source"
out.mkdir(exist_ok=True)
skirt_keys=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
record={}
ref=json.loads((root.parent/"v012/registration.json").read_text("utf8"))
rgb=np.asarray(Image.open(ref["source_file"]).convert("RGB"))
dst=cv2.warpAffine(rgb,np.asarray(ref["matrix"]),(1672,941),flags=cv2.INTER_LINEAR)
dr,dg,db=dst.astype(np.int16).transpose(2,0,1)
excess=dg-np.maximum(dr,db)
sy=np.arange(356,451)
sx=np.array([885+np.where(excess[y,885:1010]<15)[0].max() for y in sy])
sx=ndi.gaussian_filter1d(sx.astype(float),1.8)
# This is the actual leg edge from the unoccluded attachment.
profile=PchipInterpolator(sy,sx+1.1,extrapolate=True)
def silhouette(xy):
    y=np.clip(xy,356,449)
    return profile(y)+np.where(xy<356,(xy-356)*.39,0)+np.where(xy>449,(xy-449)*.29,0)

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return np.array(Image.open(p).convert("RGBA"))
def soften(v,a,b):
    z=np.clip((v-a)/(b-a),0,1)
    return z*z*(3-2*z)

def limits(a):
    y,x=np.nonzero(a)
    tops=np.full(a.shape[1],np.nan); bottoms=tops.copy()
    valid=np.unique(x)
    for col in valid:
        line=y[x==col]
        tops[col]=line.min()
        bottoms[col]=line.max()
    return valid,np.interp(np.arange(a.shape[1]),valid,tops[valid]),np.interp(np.arange(a.shape[1]),valid,bottoms[valid])

def source_rgb(name,current):
    model=ret/f"{name}_raw.png"
    art=read(model)
    rr,gg,bb=art[:,:,:3].astype(np.int16).transpose((2,0,1))
    key=(gg>rr+22)&(bb>rr+22)
    opaque=(art[:,:,3]>160)&~key
    lab,n=ndi.label(opaque)
    counts=np.bincount(lab.ravel()); counts[0]=0
    support=ndi.binary_fill_holes(lab==np.argmax(counts))
    interior=ndi.binary_erosion(support,iterations=3)&~key
    assert np.count_nonzero(interior)>40000,name
    donor=art[:,:,:3]
    sy,sx=ndi.distance_transform_edt(~interior,return_distances=False,return_indices=True)
    safe=donor[sy,sx]
    px,top,bottom=limits(support)
    width=current.shape[1]
    cx,tt,bb=limits(current[:,:,3]>=120)
    xx,yy=np.meshgrid(np.arange(width),np.arange(current.shape[0]))
    # Column-normalized mapping preserves the top suspension and the
    # lower lip of each pleat as an uninterrupted texture over its old UVs.
    x=np.clip((xx-cx[0])/max(1,cx[-1]-cx[0]),0,1)*(px[-1]-px[0])+px[0]
    x=np.clip(x,px[0]+2,px[-1]-2)
    lo=np.interp(x,np.arange(len(top)),top)
    hi=np.interp(x,np.arange(len(bottom)),bottom)
    lower=np.clip((yy-tt)/np.maximum(7,bb-tt),0,1)
    y=lo+3+lower*np.maximum(1,hi-lo-6)
    sample=np.stack([ndi.map_coordinates(safe[:,:,i],[y,x],order=1,mode="nearest")
                     for i in range(3)],axis=2).astype(float)
    real=current[:,:,3]>=225
    dbias=np.median(current[real,:3],axis=0)-np.median(sample[real,:3],axis=0)
    # Match the wardrobe palette while retaining the new folds and values.
    cap=26 if "lace" in name else 38
    material=np.clip(sample+np.clip(dbias,-cap,cap)*.85,0,255)
    meta={"model":"gpt-image-2","input_reply_sha256":digest(model),
          "changes_under_alpha_200":int(np.count_nonzero((current[:,:,3]>=200)&np.any(np.abs(material-current[:,:,:3])>=2,axis=2))),
          "donor_support_pixel_count":int(np.count_nonzero(interior))}
    return np.rint(material).astype(np.uint8),meta

def corrected_hem(name,row,a):
    x0,y0,x1,y1=row["bbox"]
    Y,X=np.mgrid[y0:y1,x0:x1]
    if name=="skirt_front":
        ease=soften(Y,349,378)
        target=silhouette(Y)+14-5*soften(Y,387,421)
        keep=1-ease*soften(X,target-1.5,target+1.5)
        # Turn the last several pixels of the painted pendant under, with a
        # gentle rounded seam in the same material and projected layer.
        keep*=1-.54*soften(Y,422,429)*soften(X,946,966)
    elif name=="skirt_lace":
        ease=soften(Y,353,376)
        target=silhouette(Y)+9
        keep=1-ease*soften(X,target-1.4,target+1.5)
    else:
        ease=soften(Y,350,376)
        target=silhouette(Y)+10
        keep=1-ease*soften(X,target-1.0,target+1.6)
    alpha=a[:,:,3].copy()
    a[:,:,3]=np.rint(alpha*keep).astype(np.uint8)
    return int(np.count_nonzero(alpha!=a[:,:,3]))

def repair_thigh(row,a):
    left,top,right,bottom=row["bbox"]
    Y,X=np.mgrid[top:bottom,left:right]
    boundary=silhouette(Y)
    influence=soften(Y,345,357)*(1-soften(Y,422,442))
    allowed=1-influence*soften(X,boundary-.8,boundary+1.0)
    alpha=a[:,:,3].copy()
    a[:,:,3]=np.rint(alpha*allowed).astype(np.uint8)
    # Restore the fragment-sized inside notch where the new attachment
    # provides unoccluded, real skin. Keep this short strip under the piping.
    D=dst[top:bottom,left:right]
    sr,sg,sb=D.astype(np.int16).transpose(2,0,1)
    good=(sr>147)&(sg>81)&(sr-sg>13)&(sg<sr)&(sb>=62)
    notch=(Y>=322)&(Y<=353)&(X>=915)&(X<=boundary-4)&good&(a[:,:,3]<128)
    if notch.any():
        a[notch,:3]=D[notch]
        a[notch,3]=236
    return {"matte_pixels_changed":int(np.count_nonzero(alpha!=a[:,:,3])),"notch_pixels_filled":int(notch.sum())}

for r in manifest["layers"]:
    name=r["id"]
    if name in skirt_keys or name=="skirt_edge":
        pre=read(base/r["file"])
        stats={}
        if name in skirt_keys:
            pre[:,:,:3],stats=source_rgb(name,pre)
        if name in {"skirt_front","skirt_lace","skirt_edge"}:
            stats["right_contour_alpha_edits"]=corrected_hem(name,r,pre)
        solid=pre[:,:,3]>=112
        labels,n=ndi.label(solid)
        area=np.bincount(labels.ravel())
        area[0]=0
        significant=area[np.argmax(area)] if n else 0
        if significant:
            attached=(labels>0)&(area[labels]>=14)
            small=((pre[:,:,3]>0)&(ndi.distance_transform_edt(~attached)>2.15))
            pre[small,3]=0
            stats["stray_alpha_pixels_removed"]=int(small.sum())
        r["file"]=f"{name}_v013.png"
        Image.fromarray(pre).save(out/r["file"])
        r["v013_texture"]=True
        r["texture_sha256"]=digest(out/r["file"])
        if name in skirt_keys:r["model"]="gpt-image-2"
        record[name]=stats
    elif name=="leg_right":
        mode={}
        for key,stem,hash_key in (("file","base","texture_sha256"),("v010_lift_alpha","lift","v010_lift_alpha_sha256")):
            oldpath=base/r[key]
            pre=read(oldpath)
            mode[stem]=repair_thigh(r,pre)
            new=f"leg_right_v013_{stem}.png"
            Image.fromarray(pre).save(out/new)
            r[key]=new
            r[hash_key]=digest(out/new)
        r["v013_texture"]=True
        record[name]=mode
    else:
        copyfile(base/r["file"],out/r["file"])
        if name=="leg_left":copyfile(base/r["v010_lift_alpha"],out/r["v010_lift_alpha"])
manifest["texture_treatment"]="V013 Image 2 repaint on four skirt layer UVs; right skirt tail and actual thigh edge corrected."
target=out/"layers.json"
target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
(root/"paint_checks_v013.json").write_text(json.dumps(record,indent=2),encoding="utf8")
print(json.dumps({"manifest_sha256":digest(target),"parts":record}))
