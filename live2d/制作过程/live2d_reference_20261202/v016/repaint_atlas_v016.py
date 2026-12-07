from pathlib import Path
import hashlib
import json

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage

root=Path(__file__).resolve().parent
layout_path=root.parent/"v015/live2d_reference_atlas_v015.json"
layout=json.loads(layout_path.read_text("utf8"))
doc=layout["rectangles"]
base_file=Path(r"I:/工作项目/shellstrom2/ShellStorm2/art_source/characters/live2d_reference_study/live2d_reference_atlas_v015.png")
assert hashlib.sha256(base_file.read_bytes()).hexdigest()==layout["atlas_sha256"]
proofs=json.loads((root/"group_guides.json").read_text("utf8"))

def rgba(path):
    image=Image.open(path).convert("RGBA")
    if image.size!=(1024,1024):
        image=image.resize((1024,1024),Image.Resampling.LANCZOS)
    return np.array(image)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def limits(mask):
    yy,xx=np.nonzero(mask)
    if not len(xx):
        return None
    return np.array([xx.min(), yy.min(), xx.max()+1, yy.max()+1],np.float32)

def visible_donor(path):
    im=rgba(path)
    if np.mean(im[:,:,3]>=128)>.82:
        rgb=im[:,:,:3].astype(np.float32)
        corner=np.concatenate((rgb[:12,:12].reshape(-1,3),rgb[:12,-12:].reshape(-1,3),
                               rgb[-12:,:12].reshape(-1,3),rgb[-12:,-12:].reshape(-1,3)))
        matte=np.median(corner,axis=0)
        delta=np.max(np.abs(rgb-matte),axis=2)
        im[:,:,3]=np.rint(255*np.clip((delta-4)/13,0,1)).astype(np.uint8)
    return im

base=rgba(base_file)
reply_files={g:root/f"{g}_image2_raw.png" for g in ("atlas","fabric","pieces")}
replies={g:visible_donor(p) for g,p in reply_files.items() if p.exists()}
assert "atlas" in replies
notes={}

def main_group(alpha,target_box):
    core=alpha>=112
    tags,n=ndimage.label(core)
    if not n:
        return core
    cx=(target_box[0]+target_box[2])/2
    cy=(target_box[1]+target_box[3])/2
    yy,xx=np.mgrid[:core.shape[0],:core.shape[1]]
    dx=max(6.,(target_box[2]-target_box[0])/2)
    dy=max(6.,(target_box[3]-target_box[1])/2)
    expected=np.exp(-.55*((xx-cx)/dx)**2-.55*((yy-cy)/dy)**2)
    area=np.bincount(tags.ravel(),weights=expected.ravel())
    area[0]=0
    main=tags==area.argmax()
    # Recover flyaway strands and detail islands immediately beside the chip.
    if main.sum()>120:
        d=ndimage.distance_transform_edt(~main)
        main|=core&(d<=5)&(expected>=.22)
    return main

def source_lab(image):
    return cv2.cvtColor(image[:,:,:3].astype(np.float32)/255,cv2.COLOR_RGB2LAB)

def remap(image,x,y,mode=cv2.INTER_LINEAR):
    return cv2.remap(image,np.float32(x),np.float32(y),interpolation=mode,
                     borderMode=cv2.BORDER_CONSTANT)

def match_candidate(ref,chip,rough,kind):
    a=ref[:,:,3]
    support=a>=110
    reference=limits(support)
    clean=main_group(chip[:,:,3],rough)
    candidate=limits(clean)
    if reference is None or candidate is None:
        return None
    yy,xx=np.mgrid[:a.shape[0],:a.shape[1]].astype(np.float32)
    ry,rx=ref.shape[:2]
    w,h=reference[2:]-reference[:2]
    dw,dh=candidate[2:]-candidate[:2]
    if min(dw,dh)<3 or np.any(np.divide([dw,dh],rough[2:]-rough[:2])<.46):
        return None
    if not .50<=(dw/max(1,dh))/(w/max(1,h))<=2:
        return None
    px=(xx-reference[0]+.5)*dw/w+candidate[0]-.5
    py=(yy-reference[1]+.5)*dh/h+candidate[1]-.5
    full_alpha=np.where(ndimage.distance_transform_edt(~clean)<=3,chip[:,:,3],0).astype(np.uint8)
    alt_a=remap(full_alpha,px,py)
    estimated=alt_a>=112
    overlap=(estimated&support).sum()
    union=(estimated|support).sum()
    iou=overlap/max(1,union)
    if iou<(.48 if kind=="atlas" else .46):
        return None
    original=source_lab(ref)
    proposal=remap(source_lab(chip),px,py)
    good=support&estimated
    if good.sum()<24:
        return None
    bias=np.clip(np.median(original[good]-proposal[good],axis=0),[-12,-8,-8],[12,8,8])
    err=np.percentile(np.linalg.norm(original[good]-proposal[good]-bias,axis=1),65)
    if err>41:
        return None
    if min(w,h)>=35:
        gt=np.where(support,original[:,:,0],0).astype(np.float32)
        dt=np.where(estimated,proposal[:,:,0]+bias[0],0).astype(np.float32)
        flow=cv2.calcOpticalFlowFarneback(gt,dt,None,.5,3,13,3,5,1.1,0)
        mag=np.linalg.norm(flow,axis=2)
        p=np.minimum(1,4.0/np.maximum(1,mag))
        remapx=xx+p*flow[:,:,0]*.72
        remapy=yy+p*flow[:,:,1]*.72
        px=remap(px,remapx,remapy)
        py=remap(py,remapx,remapy)
        alt_a=remap(full_alpha,px,py)
        proposal=remap(source_lab(chip),px,py)
    else:
        remapx,remapy=xx,yy
    return {"iou":float(iou),"err":float(err),"bias":bias,"color":proposal,"alpha":alt_a,
            "score":float(iou-.007*err),"part":kind,"ref":original}

def s(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def param(key):
    if key.startswith("skirt_"):
        return .83
    if key in {"torso","neck","arm_far","arm_near","hand_far","hand_near"}:
        return .82
    if key in {"eye","mouth","brow","gun"}:
        return .54
    if key.startswith("flash_"):
        return .52
    return .74

def options_for(key,ref):
    l,t,r,b=doc[key]["rect"]
    shape=limits(ref[:,:,3]>=110)
    if shape is None:
        return []
    options=[]
    if "atlas" in replies:
        sx=max(0,l-7)
        sy=max(0,t-7)
        ex=min(1024,r+7)
        ey=min(1024,b+7)
        chip=replies["atlas"][sy:ey,sx:ex]
        expected=shape+[l-sx,t-sy,l-sx,t-sy]
        matches=match_candidate(ref,chip,expected,"atlas")
        if matches:
            # Preserve the whole-atlas repaint wherever its registration is sound.
            matches["score"]+=.045
            options.append(matches)
    for name,parts in proofs.items():
        if name not in replies or key not in parts:
            continue
        x,y,u,v=parts[key]["guide_cell"]
        chip=replies[name][y:v,x:u]
        expected=np.array(parts[key]["guide_bbox"])-[x,y,x,y]
        matches=match_candidate(ref,chip,expected,name)
        if matches:
            options.append(matches)
    return sorted(options,key=lambda d:d["score"],reverse=True)

def curved_paint(key,ref,d):
    a=ref[:,:,3]
    new=d["color"]+d["bias"]
    original=d["ref"]
    valid=d["alpha"]>=100
    new_err=np.linalg.norm(new-original,axis=2)
    dist=ndimage.distance_transform_edt(a>=112)
    distance=ndimage.distance_transform_edt(valid)
    confidence=s(d["alpha"],60.,205.)*s(distance,0.25,2.5)
    confidence*=.25+.75*s(dist,0.,3.)
    # Follow the actual generated art, anchoring high-contrast marks in the
    # source so the original seams and facial features keep their identity.
    confidence*=1-.84*s(new_err,11,41)
    delta=(new-original)
    delta[:,:,0]=np.clip(delta[:,:,0],-18,18)
    delta[:,:,1:]=np.clip(delta[:,:,1:],-10,10)
    amount=confidence*param(key)
    dest=original+delta*amount[:,:,None]
    packed=np.rint(np.clip(cv2.cvtColor(dest.astype(np.float32),cv2.COLOR_LAB2RGB),0,1)*255).astype(np.uint8)
    output=ref.copy()
    output[a>0,:3]=packed[a>0]
    holes=0
    debris=0
    if key in {"torso","neck","arm_near","hair_back"}:
        solid=a>=105
        chips=ndimage.binary_fill_holes(solid)&~solid
        label,n=ndimage.label(chips)
        for i in range(1,n+1):
            hole=label==i
            count=int(hole.sum())
            if not 2<=count<=20 or float(np.mean(d["alpha"][hole]))<155:
                continue
            edge=ndimage.binary_dilation(hole)&~hole
            if np.percentile(a[edge],35)<150:
                continue
            holes+=count
            fill=np.clip(d["alpha"][hole],165,255)
            output[hole,3]=np.maximum(fill,a[hole]).astype(np.uint8)
            donor=np.clip(cv2.cvtColor(new.astype(np.float32),cv2.COLOR_LAB2RGB),0,1)*255
            output[hole,:3]=np.rint(donor[hole]).astype(np.uint8)
    if key=="leg_left":
        solid=a>=115
        labels,n=ndimage.label(solid)
        areas=np.bincount(labels.ravel())
        areas[0]=0
        keep=labels==areas.argmax()
        far=ndimage.distance_transform_edt(~keep)>3.6
        rim=(np.arange(a.shape[0])[:,None]<a.shape[0]*.17)
        specks=(a>0)&far&rim&(areas[labels]<=10)
        debris=int(specks.sum())
        output[specks,3]=0
    return output,holes,debris

out=base.copy()
formed={}
for key in doc:
    if key.endswith("_lift"):
        continue
    l,t,r,b=doc[key]["rect"]
    original=base[t:b,l:r].copy()
    options=options_for(key,original)
    if not options:
        notes[key]={"method":"keep_original","possible_donors":0}
        continue
    best=options[0]
    art,filled,specks=curved_paint(key,original,best)
    out[t:b,l:r]=art
    formed[key]=(original,art)
    visible=original[:,:,3]>=125
    changes=np.max(np.abs(art[:,:,:3].astype(int)-original[:,:,:3]),axis=2)
    notes[key]={
        "method":best["part"],"silhouette_registration_iou":round(best["iou"],3),
        "palette_error_deltaE":round(best["err"],2),
        "visible_px_altered_at_least_3":int(np.count_nonzero((changes>=3)&visible)),
        "visible_px":int(visible.sum()),"pinholes_filled_px":filled,"detached_dust_px":specks,
        "possible_donors":[(o["part"],round(o["score"],3)) for o in options]}
for key in ("leg_left","leg_right"):
    alternate=key+"_lift"
    l,t,r,b=doc[alternate]["rect"]
    before=base[t:b,l:r].copy()
    after=before.copy()
    if key in formed:
        orig,painted=formed[key]
        assert orig.shape==before.shape
        change=painted[:,:,:3].astype(int)-orig[:,:,:3].astype(int)
        common=(before[:,:,3]>0)&(orig[:,:,3]>0)
        after[common,:3]=np.clip(before[common,:3].astype(int)+change[common],0,255).astype(np.uint8)
        removed=(orig[:,:,3]>0)&(painted[:,:,3]==0)
        after[removed,3]=0
        out[t:b,l:r]=after
        notes[alternate]={"method":"same_paint_as_"+key,"source_method":notes[key]["method"],
                          "changed_common_px":int(np.count_nonzero(common&(np.abs(change).max(axis=2)>=3)))}
    else:
        notes[alternate]={"method":"keep_original","possible_donors":0}

# Keep five transparent safety pixels per tile and bleed only its own RGB.
for key,cell in doc.items():
    l,t,r,b=cell["allocation"]
    patch=out[t:b,l:r]
    alpha=patch[:,:,3]
    near=(alpha>35)
    dist,idx=ndimage.distance_transform_edt(~near,return_indices=True)
    bleed=(alpha==0)&(dist<=7)
    patch[bleed,:3]=patch[idx[0][bleed],idx[1][bleed],:3]
    assert not (alpha[:5].any() or alpha[-5:].any() or alpha[:,:5].any() or alpha[:,-5:].any()),key

mask0=base[:,:,3]>=128
mask1=out[:,:,3]>=128
tally={
    "direct_generator":"gpt-image-2","source":layout["atlas_sha256"],
    "model_outputs":{g:digest(reply_files[g]) for g in replies},
    "original_atlas_alpha_iou":float((mask0&mask1).sum()/(mask0|mask1).sum()),
    "changed_alpha_texels":int((base[:,:,3]!=out[:,:,3]).sum()),
    "painted_tiles":sum(n["method"]!="keep_original" for n in notes.values()),
    "notes":notes,
}
assert tally["original_atlas_alpha_iou"]>.9985
final=root/"live2d_reference_atlas_v016.png"
Image.fromarray(out).save(final,optimize=True)
tally["atlas_sha256"]=digest(final)
(root/"repaint_stats_v016.json").write_text(json.dumps(tally,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({k:v for k,v in tally.items() if k!="notes"},ensure_ascii=True))
for k,v in notes.items():
    print(k,v)



