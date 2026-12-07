"""Use the attached original for all cloth color and extend only concealed pixels."""
from pathlib import Path
from shutil import copyfile
import hashlib
import json
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

path=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
reference=np.array(Image.open(path).convert("RGBA"))
prior=root.parent/"v010/source"
v1=root.parent/"layers"
current=json.loads((prior/"layers.json").read_text("utf8"))
original=json.loads((v1/"layers.json").read_text("utf8"))
rows={r["id"]:r for r in current["layers"]}
old={r["id"]:r for r in original["layers"]}
hip=rows["pelvis"]
l,t,r,b=hip["bbox"]
yy,xx=np.mgrid[t:b,l:r]
w,h=r-l,b-t
out=root/"source"
out.mkdir(exist_ok=True)

def cropped(directory,row):
    image=Image.new("RGBA",(1672,941))
    image.paste(Image.open(directory/row["file"]).convert("RGBA"),tuple(row["bbox"][:2]))
    return np.array(image)[t:b,l:r]

def loc_poly(points,scale=3):
    layer=Image.new("L",(w*scale,h*scale))
    d=ImageDraw.Draw(layer)
    d.polygon([((x-l)*scale,(y-t)*scale) for x,y in points],fill=255)
    return np.array(layer.resize((w,h),Image.Resampling.LANCZOS))

# Determine visible ownership against the original separation, then use the
# pixels of the attached original itself. V001's hidden salmon fill is never
# used as a color source.
owners=np.full((h,w),-1)
for q in original["layers"]:
    owners[cropped(v1,q)[:,:,3]>=185]=q["order"]
raw=reference[t:b,l:r,:3]
ir,ig,ib=raw.transpose(2,0,1).astype(np.int16)
cloth=(ir-ig<74)&(ir-ig>=9)&(ib>=ig+1)&(ir<=230)&(ir-ib<70)
uncut=cropped(v1,old["pelvis"])
semantic=loc_poly([(710,259),(721,246),(737,250),(755,259),(774,265),(790,263),
                   (807,266),(815,276),(803,294),(794,305),(788,317),(795,333),
                   (789,338),(776,336),(762,325),(754,312),(744,300),(730,283),(720,271)])
direct=(owners==old["pelvis"]["order"]) & (semantic>130) & cloth
# Original visible cloth can include a partial boundary between hip and
# thigh from the source separation. Use the visible pixel only when it is
# known to be in the already isolated V001 garment support and color range.
direct|=((owners<0)&(semantic>235)&cloth&(uncut[:,:,3]>245)&(ig<197))
assert 1060<direct.sum()<7000,np.count_nonzero(direct)

original_cover=np.zeros((h,w),bool)
for label,row in old.items():
    if label.startswith("skirt") and "back" not in label:
        original_cover|=cropped(v1,row)[:,:,3]>=242
current_cover=np.zeros((h,w),bool)
for label in ("skirt_front","skirt_lace","skirt_edge"):
    current_cover|=cropped(prior,rows[label])[:,:,3]>=245
closed_skirt=original_cover&current_cover
leg_cover=np.maximum(cropped(prior,rows["leg_left"])[:,:,3],
                     cropped(prior,rows["leg_right"])[:,:,3])>=244
hidden=closed_skirt|leg_cover|((original_cover|current_cover)&
                              (ndi.distance_transform_edt(~closed_skirt)<=6.0))
# Keep the V001 coverage envelope. Fill tiny interior holes in this guide
# only. At rest all added texture sits under two verified skirt mattes.
original_envelope=ndi.binary_fill_holes(uncut[:,:,3]>=100)
original_envelope=ndi.binary_fill_holes(ndi.binary_closing(original_envelope,iterations=4))
original_envelope=ndi.gaussian_filter(original_envelope.astype(float),1.1)>.46

# Close only short interruptions between held-over cloth and the raw
# visible patch. In these interruptions the thigh still stays in front.
connected=ndi.binary_fill_holes(ndi.binary_closing((original_envelope&hidden)|direct,iterations=3))
near_backing=(ndi.distance_transform_edt(~hidden)<=4.0)
hidden|=connected&original_envelope&near_backing
extended=original_envelope&hidden&~direct
reveal=direct
# Smooth the hidden contour while retaining the pixel positions of all
# original visible texture.
a=np.maximum(ndi.gaussian_filter(extended.astype(float),.65)*np.where(hidden,255,0),
             np.where(direct,np.maximum(uncut[:,:,3],220),0)).round().astype(np.uint8)
# Retain the working V001 coverage underneath its original center seam.
# This keeps the narrow thigh contacts from exposing the dark back skirt.
known_base=cropped(prior,hip)
seam_support=(yy>=242)&(xx>=710)&(xx<=828)
a=np.maximum(a,known_base[:,:,3]*seam_support)
hidden|=(known_base[:,:,3]>0)&seam_support
groups,n=ndi.label(a>=100)
counts=np.bincount(groups.ravel())
counts[0]=0
minor=(groups>0)&(groups!=np.argmax(counts))
a[minor&~direct]=0
assert np.count_nonzero((a>0)&~hidden&~direct)==0

seam=np.interp(yy,[209,235,260,285,310,337],[784,778,773,773,778,788])
scale=np.interp(yy,[209,240,260,290,322,338],[.44,.59,.89,1.,1.,1.])
# Extend from the same selected source side, with source-coordinate folding
# toward the cloth panel as it was actually painted. It samples the original
# rather than inventing a tonal or decorative overlay.
qy=np.interp(yy,[209,232,250,275,315,338],[254,260,269,281,315,336])
qx=seam+(xx-seam)*scale
color=np.zeros((h,w,3),dtype=np.uint8)
for side in ("left","right"):
    before=xx<seam
    side_sel=before if side=="left" else ~before
    known=direct&(side_sel|(abs(xx-seam)<5))
    pts=np.column_stack((xx[known],yy[known]))
    assert len(pts)>130,(side,len(pts))
    source=raw[known].astype(float)
    distance,index=cKDTree(pts).query(np.column_stack((qx[side_sel],qy[side_sel])),k=13)
    weight=(distance+1.)**-2
    weight/=weight.sum(axis=1,keepdims=True)
    color[side_sel]=np.rint((source[index]*weight[:,:,None]).sum(axis=1)).astype(np.uint8)
filtered=ndi.gaussian_filter(color.astype(float),(2.1,2.1,0))
fill_area=(a>0)&~direct
color[fill_area]=np.rint(filtered[fill_area]).astype(np.uint8)
# Use the exact attached pixel in the original visible part of the V001
# center as well, when it is a genuine cloth-colored source pixel.
fixed=(known_base[:,:,3]>210)&(semantic>130)&cloth&(owners==old["pelvis"]["order"])
color[fixed]=raw[fixed]
color[direct]=raw[direct]
assert np.array_equal(color[direct],raw[direct])

left=(xx<seam+2.6)
right=np.clip((xx-seam+1.4)/2.8,0,1)
for name,split in (("pelvis_left",left),("pelvis_right",right)):
    Image.fromarray(np.dstack((color,np.rint(a*split).astype(np.uint8)))).save(out/f"{name}_v011.png")
Image.fromarray(np.dstack((color,a))).save(root/"resolved_hip_art.png")

items=[]
connections={}
for row in current["layers"]:
    k=row["id"]
    if k=="pelvis":
        for letter,label in (("left","左胯｜原画独立层"),("right","右胯｜原画独立层")):
            name="pelvis_"+letter
            file=f"{name}_v011.png"
            items.append({"id":name,"name":label,"group":"臀部","pivot":hip["pivot"],"order":len(items),
                          "bbox":hip["bbox"],"file":file,"mesh_container":"pelvis",
                          "texture_sha256":hashlib.sha256((out/file).read_bytes()).hexdigest()})
        continue
    q=row.copy()
    q["order"]=len(items)
    if k in {"leg_left","leg_right"}:
        x0,y0,x1,y1=q["bbox"]
        support=np.zeros((941,1672),np.uint8)
        support[t:b,l:r]=np.where(reveal,a,0)
        opacity=support[y0:y1,x0:x1]
        # Alter only the upper joint region that is already inside opaque
        # cloth coverage, and keep ~2px of shared alpha to prevent holes.
        hold=np.clip((opacity.astype(float)-197)/52,0,1)
        count={}
        for suffix,source_key,hash_key in (("base","file","texture_sha256"),("lift","v010_lift_alpha","v010_lift_alpha_sha256")):
            p=prior/q[source_key]
            base=np.array(Image.open(p).convert("RGBA"))
            tile=base.copy()
            tile[:,:,3]=np.rint(base[:,:,3]*(1-hold)).astype(np.uint8)
            assert np.array_equal(base[:,:,:3],tile[:,:,:3])
            assert np.array_equal(base[max(408-y0,0):],tile[max(408-y0,0):])
            fn=f"{k}_v011_{suffix}.png"
            Image.fromarray(tile).save(out/fn)
            q[source_key]=fn
            q[hash_key]=hashlib.sha256((out/fn).read_bytes()).hexdigest()
            count[suffix]=int(np.count_nonzero(tile[:,:,3]!=base[:,:,3]))
        connections[k]=count
    else:
        copyfile(prior/q["file"],out/q["file"])
    items.append(q)
current["layers"]=items
current["texture_treatment"]="V011 bilateral extraction from the original attachment; original same-cloth samples extend only under closed skirt layers."
current["hip_art_source"]="attached original"
current["hip_art_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
assert current["hip_art_sha256"]==current["source_sha256"]
p=out/"layers.json"
p.write_text(json.dumps(current,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
report={"direct_source_pixel_count":int(direct.sum()),"exact_direct_rgb":True,
        "hidden_fill_pixels":int((a>0).sum()-direct.sum()),"hidden_fill_outside_static_cover":0,
        "source_sha256":current["hip_art_sha256"],"source_layers":len(items),"leg_alpha_edits":connections,
        "manifest_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(root/"art_build_report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))
