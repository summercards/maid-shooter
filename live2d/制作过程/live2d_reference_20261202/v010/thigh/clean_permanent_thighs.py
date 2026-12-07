"""Remove stationary ruffle ink without changing thigh geometry or opacity."""
from pathlib import Path
import sys,hashlib,json
folder=Path(__file__).parent
work=folder.parent.parent
sys.path.insert(0,str(work/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import numpy as np

from_base=work/"v009/source"
lift=work/"v008/hip/lift_rasters"
source_v7=work/"v007/lift_rasters"
manifest=json.loads((from_base/"layers.json").read_text("utf-8"))
lookup={a["id"]:a for a in manifest["layers"]}
W,H=manifest["canvas"]
coords=json.loads((folder/"annotation_registration.json").read_text())["boxes_world"]
def smooth(t,lo,hi):
    a=np.clip((t-lo)/(hi-lo),0.,1.)
    return a*a*(3-2*a)
def hash512(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
spec={
 "leg_left":{
    "x":[648,662,676,687,700,714,726,739,751,763,779,796,807],
    "y":[345,318,294,279,268,258,263,271,278,283,297,318,337],
    "used":(650,803,240,365),"seed":(300,367),"geometry":[(237,727,55),(281,720,60),(325,713,64),(366,706,61)],
    "mark":[0]},
 "leg_right":{
    "x":[782,794,806,818,830,844,857,870,883,898,912,925,939,949,959],
    "y":[328,306,292,276,285,292,303,314,319,331,341,352,365,384,402],
    "used":(782,956,267,408),"seed":(317,405),"geometry":[(240,830,54),(287,853,63),(332,874,67),(376,897,69),(408,915,65)],
    "mark":[1,2,3]},
}

def produce(part,q):
    row=lookup[part]
    l,t,r,b=row["bbox"]
    file=from_base/row["file"]
    rest=np.asarray(Image.open(file).convert("RGBA"))
    orig_lift=np.asarray(Image.open(lift/(part+"_lift.png")).convert("RGBA"))
    artist=np.asarray(Image.open(source_v7/(part+"_rgb_artist.png")).convert("RGBA"))
    assert rest.shape==orig_lift.shape==artist.shape
    Y,X=np.mgrid[t:b,l:r]
    alpha=np.maximum(rest[...,3],orig_lift[...,3])
    xlo,xhi,ylo,yhi=q["used"]
    src=rest[...,:3].astype(np.float32).copy()
    src[(rest[...,3]==0)&(orig_lift[...,3]>0)]=orig_lift[(rest[...,3]==0)&(orig_lift[...,3]>0),:3]
    R,G,B=src.transpose(2,0,1)
    yd=np.interp(X[0,:],q["x"],q["y"])[None,:]
    d=Y-yd
    yr,xr,wr=np.asarray(q["geometry"],float).T
    mid=np.interp(Y[:,0],yr,xr)[:,None]
    width=np.interp(Y[:,0],yr,wr)[:,None]
    u=(X-mid)/width
    v=(Y-341)/80
    y0,y1=q["seed"]
    valid=(alpha>244)&(d>22)&(Y>=y0)&(Y<=y1)&(abs(u)<.94)&(R>202)&(R-G>23)&(R-G<57)&(R-B>39)&(G-B<26)
    coordinates=np.stack((np.ones(Y.shape),u,v,u*u,u*v,v*v),-1)
    A=np.linalg.lstsq(coordinates[valid],src[valid],rcond=None)[0]
    model=np.clip(coordinates@A,np.array([208,142,132]),np.array([255,235,228]))
    warm=np.exp(-((u+.18)/.75)**2-((Y-324)/103)**2)
    fade=smooth(abs(u),.52,1.20)
    art=np.dstack((236+14*warm-12*fade,175+26*warm-24*fade,166+25*warm-20*fade))
    model_rgb=model*.67+.33*art
    # Refined slide version is already painted from this image's clean skin.
    # Prefer its local shade where the artist touched an existing RGB texel.
    refined=artist[...,:3].astype(float)
    has_refine=np.max(abs(refined-src),axis=2)>3
    its_skin=(refined[...,0]>183)&(refined[...,0]-refined[...,1]>21)&(
               refined[...,0]-refined[...,1]<59)&(refined[...,1]-refined[...,2]<29)
    reuse=.43*ndi.gaussian_filter((has_refine&its_skin).astype(float),3.25)
    clean=model_rgb*(1-reuse[...,None])+refined*reuse[...,None]
    xfade=smooth(X,xlo,xlo+9)*(1-smooth(X,xhi-7,xhi))
    yfade=smooth(Y,ylo,ylo+8)*(1-smooth(Y,yhi-7,yhi))
    band=(1-smooth(-d,12,30))*(1-smooth(d,15,28))*xfade*yfade
    wrong=(R<165)|(R-G>60)|(((R-G)<34)&(G>100))|((R-B)<37)|(G-B>31)
    dead=(alpha>0)&(abs(d)<35)&(Y>=ylo)&(Y<yhi)&(X>=xlo)&(X<xhi)&wrong
    # Boxes are supplied in rendered coordinates. Give a 5 px margin for
    # the small native pose offset into source UVs.
    marked=np.zeros(Y.shape,bool)
    for i in q["mark"]:
        (a,b0),(c,d0)=coords[i]
        marked|=((X>=a-5)&(X<c+4)&(Y>=b0-6)&(Y<d0+5))
    marked&=(abs(d)<28)&(Y>ylo)&(Y<yhi)&(alpha>0)
    genuine_rim=(R>=244)&(G>=220)&(abs(u)>.75)&(Y>=363)
    broad=(1-smooth(-d,13,31))*(1-smooth(d,16,40))*xfade*yfade
    target_ink=ndi.gaussian_filter((dead|((abs(d)<13)&marked)).astype(float),2.7)
    v0=np.maximum(broad,target_ink*.89)
    v0=ndi.gaussian_filter(v0,1.8)
    real_rim=ndi.gaussian_filter(genuine_rim.astype(float),1.90)
    v0*=1-.89*real_rim
    v0*= (Y<408)&(alpha>0)&(X>=xlo)&(X<xhi)&(Y>=ylo)&(Y<=yhi)
    result=src*(1-v0[...,None])+clean*v0[...,None]
    common=np.rint(np.clip(result,0,255)).astype(np.uint8)
    # Both phases sample uniform ink. Only their original alpha planes vary.
    # Preserve the old lower-thigh raster byte-for-byte.
    base_new=rest.copy()
    lift_new=orig_lift.copy()
    changed=(Y<408)&(alpha>0)
    base_new[changed,:3]=common[changed]
    lift_new[changed,:3]=common[changed]
    wrap=(alpha==0)&(Y<408)&(ndi.distance_transform_edt(alpha==0)<=3.01)
    nearest=ndi.distance_transform_edt(alpha==0,return_distances=False,return_indices=True)
    edge=wrap&(v0[nearest[0],nearest[1]]>.025)
    pad=common[nearest[0][edge],nearest[1][edge],:]
    base_new[edge,:3]=pad
    lift_new[edge,:3]=pad
    targets=[folder/(part+"_cleaned_base.png"),folder/(part+"_cleaned_lift.png")]
    for im,path in zip((base_new,lift_new),targets):
        Image.fromarray(im).save(path)
    author_map[part]=(rest,base_new,row)
    mask=(np.max(abs(base_new[...,:3].astype(np.int16)-rest[...,:3].astype(np.int16)),axis=2)>0)&(rest[...,3]>0)
    cases={}
    for i in q["mark"]:
        (a,b0),(c,d0)=coords[i]
        inside=(X>=a)&(X<c)&(Y>=b0)&(Y<d0)
        cases[str(i+1)]={"visible_base_recolored_px":int((mask&inside).sum())}
    return {
        "bbox":row["bbox"],"base_file":targets[0].name,"lift_file":targets[1].name,
        "base_sha":hash512(targets[0]),"lift_sha":hash512(targets[1]),
        "base_alpha_equal":bool(np.array_equal(rest[...,3],base_new[...,3])),
        "lift_alpha_equal":bool(np.array_equal(orig_lift[...,3],lift_new[...,3])),
        "base_y408_down_equal":bool(np.array_equal(rest[max(408-t,0):],base_new[max(408-t,0):])),
        "lift_y408_down_equal":bool(np.array_equal(orig_lift[max(408-t,0):],lift_new[max(408-t,0):])),
        "shared_rgb_difference_on_active_alpha_px":int(np.sum((base_new[...,:3]!=lift_new[...,:3]).any(axis=2)&(alpha>0))),
        "painted_base_rgb_px":int(mask.sum()),"net_smoothing_mask_px":int((v0>.01).sum()),
        "old_hem_ink_candidate_px":int(dead.sum()),"annotated_native_roi":cases,
    }

author_map={}
stats={"source":"v009/source","lift_source":"v008/hip/lift_rasters","parts":{k:produce(k,q) for k,q in spec.items()}}
(folder/"cleaned_thigh_rasters.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
def comp(use):
    out=Image.new("RGBA",(W,H))
    for it in manifest["layers"]:
        if it["id"] in author_map and use:
            bmp=Image.fromarray(author_map[it["id"]][1])
        else:
            bmp=Image.open(from_base/it["file"]).convert("RGBA")
        out.alpha_composite(bmp,tuple(it["bbox"][:2]))
    return out
proof=Image.new("RGBA",(1040,597),(39,51,66,255))
d=ImageDraw.Draw(proof)
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",15)
for i,at in enumerate((False,True)):
    b=comp(at).crop((633,185,981,420))
    proof.alpha_composite(b,(i*515+13,28))
    d.text((i*515+16,8),"V010 clean rest mock" if at else "V009 source rest",fill="white",font=font)
for e,k in enumerate(spec):
    aa,bb,row=author_map[k]
    for i,local in enumerate((aa,bb)):
        p=Image.new("RGBA",(W,H))
        p.alpha_composite(Image.fromarray(local),tuple(row["bbox"][:2]))
        part=(650,239,807,379) if e==0 else (780,261,963,411)
        px=e*517+i*254+12
        proof.alpha_composite(p.crop(part),(px,341))
        d.text((px,315),k+(" cleaned" if i else " source"),fill="white",font=font)
proof.save(folder/"cleaned_thigh_proof.png")
print(json.dumps(stats,ensure_ascii=False,indent=2))

