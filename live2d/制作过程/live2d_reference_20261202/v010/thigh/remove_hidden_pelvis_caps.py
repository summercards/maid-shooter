"""Trim only non-cloth registration pigment in V001, supporting the joint with actual skin."""
from pathlib import Path
import sys,json,hashlib
root=Path(__file__).parent
work=root.parent.parent
sys.path.insert(0,str(work/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import numpy as np

source=root.parent/"source"
out=root/"final"
out.mkdir(exist_ok=True)
meta=json.loads((source/"layers.json").read_text("utf-8"))
rows={q["id"]:q for q in meta["layers"]}
W,H=meta["canvas"]
Y,X=np.ogrid[:H,:W]
def alpha_image(name,fn=None):
    q=rows[name]
    box=q["bbox"]
    l,t,r,b=box
    if name=="pelvis":
        asset=root/"pelvis_original_v001_fixed.png"
    elif name in ("leg_left","leg_right"):
        asset=root/(name+("_cleaned_lift_original_hips_alpha.png" if fn else "_cleaned_base.png"))
    else:
        asset=source/(fn or q["file"])
    image=np.asarray(Image.open(asset).convert("RGBA"))
    assert image.shape[:2]==(b-t,r-l)
    return image,box
def full(im,box):
    l,t,r,b=box
    a=np.zeros((H,W,4),np.uint8)
    a[t:b,l:r]=im
    return a
def curve(points,wb,stroke=None):
    l,t,r,b=wb
    scale=3
    s=np.array(points,float)
    n=len(s)
    samples=[]
    for j in range(n):
        p0,p1,p2,p3=[s[(j+k)%n] for k in (-1,0,1,2)]
        for a in np.arange(10)/10:
            p=.5*(2*p1+(-p0+p2)*a+(2*p0-5*p1+4*p2-p3)*a*a+(-p0+3*p1-3*p2+p3)*a*a*a)
            samples.append(((p[0]-l+.5)*scale,(p[1]-t+.5)*scale))
    im=Image.new("L",((r-l)*scale,(b-t)*scale))
    ImageDraw.Draw(im).polygon(samples,fill=255)
    return np.array(im.resize((r-l,b-t),Image.Resampling.LANCZOS))

base,box=alpha_image("pelvis")
l,t,r,b=box
R,G,B=base[...,:3].astype(np.int16).transpose(2,0,1)
# This line follows the original violet fabric that continues the diagonal
# left binding, original lower seam and the curved right opening. Pink caps
# to either side are sampled skin in the earliest hidden padding.
sewing=[(727,224),(744,215),(769,212),(787,214),(787,229),(786,240),
        (788,251),(796,258),(801,268),(799,282),(796,294),(789,307),
        (787,318),(791,329),(793,334),(785,338),(777,337),(769,329),
        (761,319),(751,305),(740,291),(733,276),(727,265),(723,251),(723,237)]
garment=curve(sewing,box)
yy,xx=np.mgrid[t:b,l:r]
soil=(R>=190)&(R-G>=58)&(R-B>=49)&(B-G<12)
clean=~soil
supported=(base[...,3]>0)&clean
blur=ndi.gaussian_filter(supported.astype(float),.66)
confidence=np.where((yy>=286)&(xx>=758)&(xx<=794),1.0,
        np.clip((blur-.19)/.68,0,1))
# Original lower binding antialias remains, whereas the pink hidden control
# caps lose opacity. RGB data is preserved at every pixel.
new=base.copy()
new[...,3]=np.uint8(np.rint(np.minimum(garment,base[...,3])*confidence))
assert np.array_equal(new[...,:3],base[...,:3])
original=full(base,box)
retouch=full(new,box)
changed=original[...,3]>retouch[...,3]
loss=original[...,3].astype(float)-retouch[...,3]
orig_cap=(original[...,0]>=190)&(original[...,0].astype(np.int16)-original[...,1]>=58)&(
      original[...,0].astype(np.int16)-original[...,2]>=49)&(
      original[...,2].astype(np.int16)-original[...,1]<12)&changed
sealed_underlay=ndi.binary_fill_holes(original[...,3]>135)
isolated_false_slots=sealed_underlay&(original[...,3]<110)&(retouch[...,3]<95)&(Y<296)

# Preserve the original layered frame and the motion's old RGB/alpha below
# the hips. The support follows the current thigh UVs and never extends
# beyond a recently restored V001 cap that was already in the assembly.
sourcev6=work/"v006"/"final_layers"/"layers"
v6rows={x["id"]:x for x in json.loads((sourcev6/"layers.json").read_text("utf-8"))["layers"]}
hip_stats={}
proof_images={}
def thigh(k):
    st,b0=alpha_image(k)
    fl,_=alpha_image(k,rows[k]["v010_lift_alpha"])
    sa=full(st,b0)
    fa=full(fl,b0)
    lt,tt,rr,bb=b0
    z=np.s_[tt:bb,lt:rr]
    x0,y0=np.mgrid[tt:bb,lt:rr][::-1]
    keep=retouch[...,3]
    lost=loss
    if k=="leg_left":
        sl_outline=np.interp(np.arange(H),[210,225,245,269,292,324,340],
                     [786,785,783,777,771,773,781])[:,None]
        receiver=(X<sl_outline)&(X>=695)&(Y>216)&(Y<338)
        skin_floor=304
        locus=np.interp(np.arange(H),[219,263,314,365],[723,722,719,709])[:,None]
        colors=[236.,176.,168.]
    else:
        sl_outline=np.interp(np.arange(H),[211,230,255,278,299,318,338],
                     [782,784,790,792,792,793,792])[:,None]
        receiver=(X>=sl_outline)&(X<879)&(Y>217)&(Y<339)
        skin_floor=319
        locus=np.interp(np.arange(H),[220,277,324,364],[832,849,873,892])[:,None]
        colors=[237.,180.,170.]
    # Resist rebuilding material across the sewn center garment. The upper
    # cap follows the accepted thigh UV envelope: V006 same leg dimensions
    # show whether a cap pixel is actually supported by that ArtMesh.
    prev=v6rows[k]
    old_st=full(np.asarray(Image.open(sourcev6/prev["file"]).convert("RGBA")),prev["bbox"])
    mesh_safe=ndi.binary_dilation(old_st[...,3]>=110,iterations=6)
    need=((lost>24)|isolated_false_slots)&receiver&(keep<210)&mesh_safe
    fill=np.minimum(255.,(lost+keep.astype(float)*.2))
    fill[isolated_false_slots]=255.
    # A narrow overlap of one pixel lets the petticoat open without exposing
    # the previous V001 placeholder or a background crack at the binding.
    broad=ndi.gaussian_filter((need.astype(np.float32)*fill),.72)
    desired=np.uint8(np.clip(np.rint(np.maximum(broad,need*fill)),0,255))
    desired[~(ndi.binary_dilation(need,iterations=1)&receiver&((original[...,3]>0)|isolated_false_slots))]=0
    extra=(desired>0)&(np.maximum(sa[...,3],fa[...,3])<238)
    candidate=(fa[...,3]>240)&(Y>=skin_floor)&(Y<401)&(fa[...,0]>195)&(
               fa[...,0].astype(np.int16)-fa[...,1]>=19)&(fa[...,0].astype(np.int16)-fa[...,1]<62)
    near=ndi.distance_transform_edt(~candidate,return_distances=False,return_indices=True)
    sample=ndi.gaussian_filter(fa[near[0],near[1],:3].astype(float),(4.,4.,0))
    d=(X-locus)
    light=np.exp(-(d/41)**2-((Y-skin_floor+6)/76)**2)
    radial=np.clip((np.abs(d)-25)/61,0,.63)
    descriptor=np.stack((colors[0]+13*light-14*radial,
                         colors[1]+26*light-29*radial,
                         colors[2]+26*light-27*radial),axis=-1)
    painted=np.rint(np.clip(sample*.60+descriptor*.40,0,255)).astype(np.uint8)
    sa[extra,:3]=painted[extra]
    fa[extra,:3]=painted[extra]
    # If a predecessor diagnostic used different alpha on the first phase,
    # keep each original alpha outside the trimmable area exactly.
    sa[...,3]=np.maximum(sa[...,3],desired)
    fa[...,3]=np.maximum(fa[...,3],desired)
    assert np.array_equal(sa[408:],full(st,b0)[408:]) and np.array_equal(fa[408:],full(fl,b0)[408:])
    files=[out/(k+"_final_base.png"),out/(k+"_final_lift.png")]
    for a,dest in zip((sa[z],fa[z]),files):
        Image.fromarray(a).save(dest)
    proof_images[k]=(sa,fa)
    return {"bbox":b0,"body_join_skin_texels":int(extra.sum()),
            "clip_alpha_recovery_base_px":int((sa[z][...,3]!=st[...,3]).sum()),
            "clip_alpha_recovery_lift_px":int((fa[z][...,3]!=fl[...,3]).sum()),
            "old_coral_receiving_opacity_pixels":int((need&orig_cap).sum()),
            "base_file":files[0].name,"lift_file":files[1].name}
hip_stats["leg_left"]=thigh("leg_left")
hip_stats["leg_right"]=thigh("leg_right")
p=out/"pelvis_original_v001_cloth_alpha.png"
Image.fromarray(new).save(p)
stats={"earliest_original_pelvis_rgb_byte_identical":True,"pelvis_bbox":box,
       "pelvis_file":p.name,"trimmed_pelvis_alpha_pixels":int(changed.sum()),
       "pink_hidden_underdraw_pixels_removed":int(orig_cap.sum()),
       "old_internal_matte_slots_recovered_space_px":int(isolated_false_slots.sum()),
       "pelvis_shaved_alpha_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"legs":hip_stats}
(out/"cap_cleanup_audit.json").write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding="utf-8")

def compose(before,lift_available):
    im=Image.new("RGBA",(W,H))
    # Simulated reveal without front/rear petticoat. Actual proof is Blender.
    for k in ("skirt_back","pelvis","leg_left","leg_right","torso"):
        q=rows[k]
        if k=="pelvis":
            raster=base if before else new
        elif k in proof_images:
            if before:
                raster,_=alpha_image(k,rows[k]["v010_lift_alpha"] if lift_available else None)
            else:
                u,v,w,z=q["bbox"]
                raster=proof_images[k][int(lift_available)][v:z,u:w]
        else:
            raster,_=alpha_image(k)
        im.alpha_composite(Image.fromarray(raster),tuple(q["bbox"][:2]))
    return im
proof=Image.new("RGBA",(1190,555),(38,50,62,255))
d=ImageDraw.Draw(proof)
f=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",15)
bb=(650,202,912,373)
shots=[(Image.fromarray(original),"Original V001 solo"),(Image.fromarray(retouch),"Only garment opacity remains"),
       (compose(True,True),"Previous high-lift source blend"),(compose(False,True),"Clean skin support under old cloth")]
for j,(src,name) in enumerate(shots):
    x=17+(j%2)*578;y=15+(j//2)*256
    d.text((x,y),name,fill="white",font=f)
    pic=src.crop(bb)
    proof.alpha_composite(pic.resize((420,242),Image.Resampling.LANCZOS),(x,y+23))
proof.save(out/"cap_cleanup_proof.png")
print(json.dumps(stats,ensure_ascii=False,indent=2))

