"""Re-register the supplied high-lift cloth, preserving the original still."""
from pathlib import Path
import hashlib
import json
import shutil
import sys

root=Path(__file__).parent
work=root.parent.parent
sys.path.insert(0,str(work/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

source=work/"v006"/"layers"
out=root/"layers"
out.mkdir(exist_ok=True)
ref2=Path(sys.argv[1])
ref3=Path(sys.argv[2])
manifest=json.loads((source/"layers.json").read_text(encoding="utf-8"))
w,h=manifest["canvas"]
Y,X=np.ogrid[:h,:w]
default={"pelvis","leg_left","leg_right"}
rgba={}
im_v6=np.asarray(Image.open(work/"v006"/"layers_composite.png").convert("RGBA"))
still=np.asarray(Image.open(work/"reference_chroma_key.png").convert("RGBA"))
orig_paint=still[...,:3]
trace=(X>=635)&(X<=956)&(Y>=191)&(Y<=408)

def traced(shape,bb,scale=1,stroke=None):
    l,t,r,b=bb
    a=np.asarray(shape,float)
    npnt=len(a)
    pts=[]
    def point(i):
        return a[i%npnt] if stroke is None else a[min(max(i,0),npnt-1)]
    for j in range(npnt if stroke is None else npnt-1):
        p0,p1,p2,p3=(point(j+d) for d in (-1,0,1,2))
        for tt in np.arange(10)/10:
            v=.5*(2*p1+(-p0+p2)*tt+(2*p0-5*p1+4*p2-p3)*tt**2+(-p0+3*p1-3*p2+p3)*tt**3)
            pts.append(((v[0]-l+.5)*scale,(v[1]-t+.5)*scale))
    im=Image.new("L",((r-l)*scale,(b-t)*scale),0)
    d=ImageDraw.Draw(im)
    if stroke is None:
        d.polygon(pts,fill=255)
    else:
        d.line(pts,fill=255,width=max(1,round(stroke*scale)),joint="curve")
    return np.array(im.resize((r-l,b-t),Image.Resampling.LANCZOS)) if scale>1 else np.array(im)

def whole(shape,stroke=None):
    return traced(shape,(0,0,w,h),1,stroke)>127

def embedded(directory,row):
    l,t,r,b=row["bbox"]
    plane=np.zeros((h,w,4),np.uint8)
    plane[t:b,l:r]=np.asarray(Image.open(directory/row["file"]).convert("RGBA"))
    return plane

def labelmap(directory,rows):
    labels=np.full((h,w),-1,np.int16)
    for row in rows:
        l,t,r,b=row["bbox"]
        arr=np.asarray(Image.open(directory/row["file"]).convert("RGBA"))
        label=labels[t:b,l:r]
        label[arr[...,3]>=220]=row["order"]
    return labels

rows={i["id"]:i for i in manifest["layers"]}
for part in default|{"skirt_lace","skirt_front","skirt_edge","skirt_bow","torso"}:
    rgba[part]=embedded(source,rows[part])
original_layer_dir=work/"layers"
orig_manifest=json.loads((original_layer_dir/"layers.json").read_text(encoding="utf-8"))
original=labelmap(original_layer_dir,orig_manifest["layers"])
orders={r["id"]:r["order"] for r in orig_manifest["layers"]}
current=labelmap(source,manifest["layers"])
orig_pelvis=original==orders["pelvis"]
v6_pelvis_exposed=current==rows["pelvis"]["order"]

# These are the original exposed cloth pixels and nothing from the Version 6
# redesigned piece. On the perimeter the source color is preserved even
# when the still drawing contains a thin antialiased contact shadow.
left_source=trace&(original==orders["thigh_left"])&(still[...,3]==255)&(Y<408)
right_source=trace&(original==orders["thigh_right"])&(still[...,3]==255)&(Y<408)
source_cloth_outline=whole([(710,258),(722,247),(734,250),(749,259),(770,266),(788,268),
    (806,267),(813,276),(805,288),(795,303),(788,316),(792,328),(795,336),
    (783,338),(774,335),(765,328),(756,315),(747,304),(735,286),(719,270)])
cloth_pinned=orig_pelvis&source_cloth_outline&(still[...,3]>229)
# Keep the exact exposed V6 owner where it corresponds to the original cloth.
visible=cloth_pinned | (v6_pelvis_exposed&source_cloth_outline&(still[...,3]>229))
upper={}
for k,hold in (("leg_left",left_source),("leg_right",right_source)):
    layer=rgba[k].copy()
    # Restore original visible source RGB while preserving the newer mesh
    # silhouette and its exact lower thigh texture/alpha.
    trusted=hold&~visible
    start_holes=trusted&(layer[...,3]<220)
    layer[trusted,:3]=orig_paint[trusted]
    layer[trusted,3]=255
    upper[k]=dict(trusted_source_texels=int(trusted.sum()),restored_original_alpha_px=int(start_holes.sum()))
    rgba[k]=layer

# Fig 3 shows the exact soft off-white cloth and original continuous seam.
# Trace its visible fabric separately from the ruffle and from the body.
fig3=Image.open(ref3).convert("RGB")
donor=np.asarray(fig3,np.float32)
donor_shape=[(326,221),(338,211),(353,195),(371,188),(386,197),
    (401,207),(418,215),(432,218),(443,214),(455,225),(474,229),
    (491,231),(505,230),(517,232),(532,242),(545,254),(557,268),
    (575,283),(593,303),(578,299),(561,290),(547,286),(529,284),
    (511,284),(493,289),(476,296),(463,306),(454,320),(449,335),
    (443,347),(430,335),(414,320),(401,308),(384,290),(370,279),
    (356,266),(341,249),(329,235)]
donor_alpha=traced(donor_shape,(0,0,fig3.width,fig3.height))>127
donor_seam=[(444,217),(440,230),(434,246),(430,264),(426,282),
            (427,303),(433,321),(443,344)]

# Pair corresponding fabric landmarks. Upper anchors sit behind the rest
# dress and draw only if that area is completely covered by other textures.
land_ours=[
    (686,244),(705,227),(728,214),(753,215),(779,222),(803,220),
    (831,230),(856,241),(876,253),(901,275),(917,305),
    (694,259),(720,278),(745,302),(766,322),(787,335),
    (795,321),(811,307),(834,296),(861,292),(880,297),(900,308),(918,327),
    (780,247),(777,274),(778,297),(786,326),
]
land_theirs=[
    (332,219),(349,201),(373,189),(402,209),(438,221),(454,223),
    (480,228),(512,233),(536,244),(559,270),(580,289),
    (331,235),(364,276),(392,305),(421,332),(444,345),
    (451,327),(468,303),(501,287),(529,281),(553,286),(578,297),(593,307),
    (438,236),(428,262),(428,296),(439,333),
]
slab=(663,194,942,352)
bx,by,br,bb=slab
hyp=RBFInterpolator(np.asarray(land_ours,float),np.asarray(land_theirs,float),
                    kernel="thin_plate_spline",smoothing=35)
yy,xx=np.mgrid[by:bb,bx:br]
warp=hyp(np.column_stack((xx.ravel(),yy.ravel()))).reshape(yy.shape+(2,))
coords=warp[...,::-1].transpose(2,0,1)
# Closest source-cloth color outside the mapped donor mask is its continuation.
# This protects the warping interpolation from copying bright skin or green.
near=ndi.distance_transform_edt(~donor_alpha,return_distances=False,return_indices=True)
safe_donor=donor[near[0],near[1]]
fit=np.stack([ndi.map_coordinates(safe_donor[...,i],coords,order=1,mode="nearest")
              for i in range(3)],axis=-1)
valid_donor=ndi.map_coordinates(donor_alpha.astype(np.float32),coords,order=1,mode="constant")>.72
# Calibrate the slight video/still color difference from the adjacent original
# mauve cloth. Preserve the donor's soft dark seam rather than drawing a band.
fitted=(fit*np.array([.91,.89,.95])+np.array([13.,13.,11.]))
shadow_continuation=ndi.gaussian_filter(fitted,(3.9,3.9,0))
blend=np.where(valid_donor,.14,.85)[...,None]
fit=fitted*(1-blend)+shadow_continuation*blend
target_shape=[(680,252),(688,227),(710,211),(734,201),(770,201),
    (804,207),(837,217),(863,232),(888,248),(907,271),(924,304),(925,330),
    (918,329),(900,310),(881,298),(862,293),(844,294),(829,300),
    (811,311),(798,325),(792,341),(784,336),(774,325),(763,317),
    (749,307),(736,296),(720,282),(705,268),(695,260),(685,258)]
want=traced(target_shape,slab,3).astype(np.float32)/255
wides=np.zeros((h,w),np.float32)
wides[by:bb,bx:br]=want
covered=np.zeros((h,w),bool)
for part in ("skirt_front","skirt_lace","skirt_edge","skirt_bow","torso"):
    covered|=(rgba[part][...,3]==255)
# This is the strict guard: no new color may cover an exposed still-leg pixel.
leg_cover=(rgba["leg_left"][...,3]==255)|(rgba["leg_right"][...,3]==255)
extension=(covered|leg_cover)&(wides>.035)&~visible&(still[...,3]>229)
pelvis=np.zeros((h,w,4),np.uint8)
color=np.zeros((h,w,3),np.float32)
color[by:bb,bx:br]=fit
if visible.any():
    vi=ndi.distance_transform_edt(~visible,return_distances=False,return_indices=True)
    near_source=orig_paint[vi[0],vi[1]].astype(np.float32)
    dist=ndi.distance_transform_edt(~visible)
    x=np.clip(dist/11,0.,1.)
    donor_weight=.48+.52*x*x*(3-2*x)
    color=color*donor_weight[...,None]+near_source*(1-donor_weight[...,None])
pelvis[extension,:3]=np.rint(color[extension]).clip(0,255).astype(np.uint8)
pelvis[extension,3]=np.rint(wides[extension]*255).clip(0,255).astype(np.uint8)
pelvis[visible,:3]=orig_paint[visible]
pelvis[visible,3]=255
rgba["pelvis"]=pelvis
# Original compositing order: pending edges of the hidden sheet remain
# underneath thigh pixels that the source still already exposes. Retire
# predecessor thigh masks only where the original dress fully covers them.
for k in ("leg_left","leg_right"):
    layer=rgba[k]
    old_hidden=(layer[...,3]>0)&covered&extension&(wides>.92)&(Y<339)
    prior_guard=visible&~covered
    old_top=(layer[...,3]>0)&(Y>=203)&(Y<296)&covered
    corner=(X<686)&(Y<265) if k=="leg_left" else (X>899)&(Y<295)
    old_corner=old_top&corner
    remove=(old_hidden|prior_guard|old_corner)&(Y<408)
    upper[k]["retired_hidden_original_underlap_px"]=int(old_hidden.sum())
    upper[k]["retired_hidden_corner_px"]=int(old_corner.sum())
    layer[remove]=0
order=list(rows)
def padded(im):
    y,x=np.nonzero(im[...,3]>0)
    l,t,r,b=max(0,int(x.min())-4),max(0,int(y.min())-4),min(w,int(x.max())+5),min(h,int(y.max())+5)
    img=im[t:b,l:r].copy()
    a=img[...,3]>0
    edge=(~a)&(ndi.distance_transform_edt(~a)<3.4)
    ib=ndi.distance_transform_edt(~a,return_distances=False,return_indices=True)
    img[edge,:3]=img[ib[0][edge],ib[1][edge],:3]
    return (l,t,r,b),img

result=Image.new("RGBA",(w,h))
rows_out=[]
for i,part in enumerate(order):
    q=rows[part]
    q["order"]=i
    if part not in default:
        shutil.copy2(source/q["file"],out/q["file"])
        result.alpha_composite(Image.open(source/q["file"]).convert("RGBA"),dest=tuple(q["bbox"][:2]))
    else:
        bbox,small=padded(rgba[part])
        Image.fromarray(small).save(out/q["file"])
        q["bbox"]=list(bbox)
        if part=="pelvis":
            q["name"]="臀部｜原画服装补底"
            q["material_role"]="Original visible still RGB, with registered Fig 3 donor behind opaque static clothes or thighs."
            q["visible_px"]=int(visible.sum())
            q["hidden_fill_px"]=int(extension.sum())
            q["guide_hidden_px"]=int((valid_donor&extension[by:bb,bx:br]).sum())
            q["patch_px"]=0
        result.alpha_composite(Image.fromarray(small),dest=tuple(bbox[:2]))
    rows_out.append(q)
manifest["texture_treatment"]="Original exposed fabric / upper-leg source pixels plus strictly occluded registration from Fig 3"
manifest["layers"]=rows_out
(out/"layers.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
result.save(root/"layers_composite.png")
shutil.copy2(work/"reference_chroma_key.png",root/"reference_chroma_key.png")

# Check source invariants after the exact stack, so the metric observes what
# Blender/Cubism is expected to show rather than inspecting a prior field.
rest=np.array(result)
part_visible=visible&~covered
add_visible=extension&~(covered|leg_cover)
old_alpha=im_v6[...,3]>=128
new_alpha=rest[...,3]>=128
tests={
    "manifest_sha256":hashlib.sha256((out/"layers.json").read_bytes()).hexdigest(),
    "fig2_reference_sha256":hashlib.sha256(ref2.read_bytes()).hexdigest(),
    "fig3_donor_sha256":hashlib.sha256(ref3.read_bytes()).hexdigest(),
    "layer_count":len(rows_out),
    "rest_source_cloth_pixels":int(part_visible.sum()),
    "rest_original_cloth_exact":int((np.all(rest[part_visible,:3]==orig_paint[part_visible],axis=1)).sum()),
    "added_cloth_outside_opaque_cover":int(add_visible.sum()),
    "added_hidden_cloth_pixels":int(extension.sum()),
    "direct_registered_donor_pixels":int((extension[by:bb,bx:br]&valid_donor).sum()),
    "hip_alpha_present_px":int((pelvis[...,3]>=128).sum()),
    "hip_connected_alpha_regions":int(ndi.label(pelvis[...,3]>=128,structure=np.ones((3,3),np.uint8))[1]),
    "legs":upper,
    "legs_from_y408_byte_identical":{},
    "silhouette_iou_with_v6_no_repaint":float((old_alpha&new_alpha).sum()/(old_alpha|new_alpha).sum()),
}
for k in ("leg_left","leg_right"):
    tests["legs_from_y408_byte_identical"][k]=bool(np.array_equal(rgba[k][408:],embedded(source,rows[k] if False else next(q for q in json.loads((source/"layers.json").read_text(encoding="utf-8"))["layers"] if q["id"]==k))[408:]))
(root/"provenance.json").write_text(json.dumps(tests,indent=2,ensure_ascii=False),encoding="utf-8")

wbox=(643,179,952,359)
proof=Image.new("RGBA",(1320,260),(37,49,62,255))
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",14)
d=ImageDraw.Draw(proof)
reveal=Image.new("RGBA",(w,h))
for k in ("skirt_back","pelvis","leg_left","leg_right"):
    data=rgba.get(k)
    if data is None:
        data=embedded(source,next(q for q in manifest["layers"] if q["id"]==k))
    reveal.alpha_composite(Image.fromarray(data))
pics=[(Image.fromarray(still),"Original still source"),
      (result,"V007 modeled rest"),
      (reveal,"Exposed original-style layer"),
      (Image.fromarray(pelvis),"Pelvis material only")]
for i,(im,title) in enumerate(pics):
    xx=8+330*i
    d.text((xx+2,12),title,fill="white",font=font)
    proof.alpha_composite(im.crop(wbox),(xx,38))
proof.save(root/"original_cloth_reveal_proof.png")
print(json.dumps(tests,ensure_ascii=False,indent=2))

