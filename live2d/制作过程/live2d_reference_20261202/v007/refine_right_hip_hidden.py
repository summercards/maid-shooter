"""Optional upper-right dormant skin cleanup, without replacing exposed source skin."""
from pathlib import Path
import sys,json,hashlib,shutil
root=Path(__file__).parent
project=root.parent
sys.path.insert(0,str(project/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import ndimage as ndi

restore_seam="--source-seam" in sys.argv
source=root/"hip"
out=root/("hip_refine_source_seam" if restore_seam else "hip_refine")
(out/"layers").mkdir(parents=True,exist_ok=True)
orig=np.asarray(Image.open(project/"reference_chroma_key.png").convert("RGBA"))
old_fit=np.asarray(Image.open(source/"layers_composite.png").convert("RGBA"))
manifest=json.loads((source/"layers/layers.json").read_text(encoding="utf-8"))
W,H=manifest["canvas"]
Y,X=np.ogrid[:H,:W]
rows={q["id"]:q for q in manifest["layers"]}

def get(k):
    l,t,r,b=rows[k]["bbox"]
    result=np.zeros((H,W,4),np.uint8)
    result[t:b,l:r]=np.array(Image.open(source/"layers"/rows[k]["file"]).convert("RGBA"))
    return result

leg=get("leg_right")
initial=leg.copy()
lace=get("skirt_lace")
front=get("skirt_front")
edge=get("skirt_edge")
torso=get("torso")
covered=(lace[...,3]==255)|(front[...,3]==255)|(edge[...,3]==255)|(torso[...,3]==255)
red,green,blue=leg[...,:3].astype(np.float32).transpose(2,0,1)
sr,sg,sb=orig[...,:3].astype(np.float32).transpose(2,0,1)
span=np.interp(np.arange(W),
    [786,804,820,834,847,861,876,892,906,918,930,942,951],
    [316,286,274,285,294,305,309,325,334,342,356,370,381])[None,:]
lane=(X>=794)&(X<=950)&(Y>=253)&(Y<395)&(abs(Y-span)<26)
original_skin=(sr>164)&(sr-sg>22)&(sr-sb>35)&(sg-sb>5)&(orig[...,3]>=239)
original_cream=(sr>139)&(sr-sb<56)&(sr-sg<54)&(sb>=sg-17)
original_wine=(sr<126)&(sg<83)&(sb>sg-12)
dirty=(red<169)|((red-green)>57)|((red-blue)<42)|((green-blue)>26)|((red-green)<32)
# Current source-exposed skin stays byte identical. Strict pass affects only
# original dormant regions guarded by fully opaque upper clothes.
fix=lane&covered&(leg[...,3]>0)&(dirty|~original_skin)
rim=ndi.binary_dilation(fix,iterations=3)&lane&covered&(leg[...,3]>0)
seed=(X>=794)&(X<964)&(Y>297)&(Y<449)&(Y-span>23)&(leg[...,3]>245)&(red>192)&(red-green>25)&(red-blue>30)&(green-blue<27)
n=ndi.distance_transform_edt(~seed,return_distances=False,return_indices=True)
palette=leg[n[0],n[1],:3].astype(float)
palette=ndi.gaussian_filter(palette,(5.6,5.6,0))
center=np.interp(np.arange(H),[249,287,332,380,430],[832,850,875,896,917])[:,None]
xq=(X-center)/68
lit=np.exp(-((xq+.19)/.76)**2-((Y-331)/90)**2)
drop=np.clip((abs(xq)-.27)*.75,0,.56)
shade=np.dstack((231+16*lit-15*drop,170+25*lit-28*drop,162+22*lit-22*drop))
paint=.57*palette+.43*shade
opacity=np.maximum(fix*.98,ndi.gaussian_filter((rim|fix).astype(float),2.25)*.93)
opacity*=covered&lane&(leg[...,3]>0)
filled=lane&covered&(leg[...,3]<146)&ndi.binary_fill_holes(ndi.binary_closing(leg[...,3]>160,iterations=2))
leg[filled,3]=255
opacity[filled]=1
def repaint(dst,loc,coeff):
    raw=dst[...,:3].astype(float)
    a=coeff[...,None]
    mixed=raw*(1-a)+paint*a
    dst[loc,:3]=np.rint(mixed[loc]).clip(0,255).astype(np.uint8)
repaint(leg,opacity>0,opacity)
edited={"leg_right":leg}
source_seam={}
if restore_seam:
    # Separate optional operation where the V7 composite actually shows red
    # leg but the corresponding original source clearly shows cloth instead.
    # Source-visible skin pixels keep their exact input ownership and RGBA.
    body_owner=lane&~covered&(initial[...,3]>170)&(orig[...,3]>=242)
    body_owner&=(X>=831)&(Y>279)&(abs(Y-span)<16)
    # Keep a physical white lower hem and separate dark drape. The old
    # imprinted red does not move with the leg when this actual hem moves.
    cloth=body_owner&~original_skin&(original_cream|original_wine)
    cream=cloth&original_cream&~original_wine
    wine=cloth&original_wine
    lace[cream]=orig[cream]
    front[wine]=orig[wine]
    touch=cream|wine
    repaint(leg,touch,touch*.99)
    source_seam={"source_lace_restored_px":int(cream.sum()),"source_dark_outer_restored_px":int(wine.sum())}
    edited.update(skirt_lace=lace,skirt_front=front)

def pack(arr):
    yy,xx=np.nonzero(arr[...,3]>0)
    l,t,r,b=max(0,int(xx.min())-4),max(0,int(yy.min())-4),min(W,int(xx.max())+5),min(H,int(yy.max())+5)
    crop=arr[t:b,l:r].copy()
    a=crop[...,3]>0
    ext=(~a)&(ndi.distance_transform_edt(~a)<=3.2)
    pp=ndi.distance_transform_edt(~a,return_distances=False,return_indices=True)
    crop[ext,:3]=crop[pp[0][ext],pp[1][ext],:3]
    return [l,t,r,b],crop
new=Image.new("RGBA",(W,H))
for row in manifest["layers"]:
    k=row["id"]
    src=source/"layers"/row["file"]
    dst=out/"layers"/row["file"]
    if k not in edited:
        shutil.copy2(src,dst)
        f=Image.open(src).convert("RGBA")
    else:
        box,a=pack(edited[k])
        row["bbox"]=box
        f=Image.fromarray(a)
        f.save(dst)
    new.alpha_composite(f,dest=tuple(row["bbox"][:2]))
manifest["texture_treatment"]+="; upper-right dormant material cleanup"
if restore_seam:
    manifest["texture_treatment"]+="; original seam pigment restored to cloth layers"
(out/"layers/layers.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
new.save(out/"layers_composite.png")
d=np.asarray(new)
change=(d!=old_fit).any(axis=2)
old_skin=original_skin&~covered&(initial[...,3]>200)&lane
restored_skin=int(np.sum(old_skin&change))
check=dict(only_upper_dormant_cut=not restore_seam,covered_foreign_material_px=int(fix.sum()),dormant_recolored_px=int(np.sum(opacity>0)),
    alpha_slot_filled_px=int(filled.sum()),rest_rgba_changed_px=int(change.sum()),original_exposed_skin_changed_px=restored_skin,
    y408_down_byte_identical=bool(np.array_equal(initial[408:],leg[408:])),
    layer_manifest_sha256=hashlib.sha256((out/"layers/layers.json").read_bytes()).hexdigest())|source_seam
(out/"optional_refine_check.json").write_text(json.dumps(check,indent=2),encoding="utf-8")
proof=Image.new("RGBA",(925,240),(37,49,62,255))
label=ImageDraw.Draw(proof)
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",14)
bb=(780,245,960,405)
parts=[(Image.fromarray(initial),"Previous right thigh alone"),(Image.fromarray(leg),"Corrected right thigh alone"),
       (Image.fromarray(old_fit),"Previous rest"),(new,"New rest")]
for j,(canvas,name) in enumerate(parts):
  x=9+j*229
  proof.alpha_composite(canvas.crop(bb),(x+7,31))
  label.text((x,9),name,fill="white",font=font)
proof.save(out/"upper_right_join_proof.png")
print(json.dumps(check,ensure_ascii=False,indent=2))

