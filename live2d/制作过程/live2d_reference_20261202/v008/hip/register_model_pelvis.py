"""Register an image-2 garment plate to the preserved V007 pelvis ArtMesh."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

root=Path(__file__).parent
project=root.parent.parent
sys.path.insert(0,str(project/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument("donor",type=Path)
parser.add_argument("markers",type=Path)
parser.add_argument("--dest",type=Path,default=root)
args=parser.parse_args()
out=args.dest
source=project/"v007"/"source"
lift_root=project/"v007"/"lift_rasters"
meta=json.loads((source/"layers.json").read_text("utf-8"))
rows={q["id"]:q for q in meta["layers"]}
canvas=tuple(meta["canvas"])
row=rows["pelvis"]
l,t,r,b=row["bbox"]
plate=(r-l,b-t)
src_rest=Image.open(source/row["file"]).convert("RGBA")
src_lift=Image.open(lift_root/"pelvis_lift.png").convert("RGBA")
assert src_rest.size==src_lift.size==plate
rest=np.asarray(src_rest).copy()
lift=np.asarray(src_lift).copy()
donorImage=Image.open(args.donor).convert("RGBA")
donor=np.asarray(donorImage)
cfg=json.loads(args.markers.read_text(encoding="utf-8-sig"))
def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def mask_of(points,wb):
    mask=Image.new("L",wb,0)
    ImageDraw.Draw(mask).polygon([tuple(xy) for xy in points],fill=255)
    return np.asarray(mask)>127

def expand_clean_colors(paint,valid):
    assert valid.any(),"No selected cloth donor pixels"
    near=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    color=paint[near[0],near[1],:3].astype(np.float32)
    return color

target=np.array(cfg["target_fabric_landmarks_xy"],float)
origin=np.array(cfg["model_fabric_landmarks_xy"],float)
assert target.shape==origin.shape and len(target)>=7
mask=donor[...,3]>=245
if "donor_mask_polygon_xy" in cfg:
    mask&=mask_of(cfg["donor_mask_polygon_xy"],donorImage.size)
if cfg.get("discard_key_green",True):
    pix=donor[...,:3].astype(np.int16)
    mask&=(pix[...,1]-np.maximum(pix[...,0],pix[...,2])<25)
    mask&=~((pix[...,2]>pix[...,0]+25)&(pix[...,1]>pix[...,0]+23)&
           (pix[...,2]>=125)&(pix[...,1]>=115))
alpha_mask=ndi.binary_fill_holes(mask)
test_area=ndi.binary_erosion(alpha_mask,iterations=int(cfg.get("donor_erosion",2)))
sample_ok=mask&test_area
if not sample_ok.any():
    raise RuntimeError("Garment donor needs a clear interior")
warp_fit=RBFInterpolator(target,origin,smoothing=np.full(len(origin),float(cfg.get("registration_smoothing",16.))),
                         kernel="thin_plate_spline")
yy,xx=np.mgrid[t:b,l:r]
grid=np.column_stack((xx.ravel(),yy.ravel()))
back=warp_fit(grid).reshape((b-t,r-l,2))
idx=back[...,::-1].transpose(2,0,1)
fish=expand_clean_colors(donor,sample_ok)
sample=np.stack([ndi.map_coordinates(fish[...,i],idx,order=1,mode="nearest")
                 for i in range(3)],axis=-1)
mapped=ndi.map_coordinates(sample_ok.astype(float),idx,order=1,mode="constant",cval=0)
valid=mapped>.75
active=lift[...,3]>4
direct=active&valid
known_model_frac=float(direct.sum()/max(int(active.sum()),1))

# Keep the model's genuine folds intact at all interior pixels. At exactly
# supervised borders, color from the nearest model garment extends through
# the tiny part of the prior envelope outside the projected model.
if known_model_frac<float(cfg.get("minimum_model_coverage",.46)):
    raise RuntimeError(f"Poor garment-to-envelope transfer: {known_model_frac:.3f}. Register again.")
sample=np.clip(sample*np.asarray(cfg.get("rgb_gain",[1,1,1]))+np.asarray(cfg.get("rgb_offset",[0,0,0])),0,255)
if cfg.get("match_luma"):
    # Match only median lightness, preserving the donor's hue and details.
    quiet=(lift[...,3]>245)&(yy>222)&(yy<314)&(xx>723)&(xx<883)&valid
    m0=np.median(lift[quiet,:3]@np.array([.2126,.7152,.0722]))
    m1=np.median(sample[quiet]@np.array([.2126,.7152,.0722]))
    delta=np.clip((m0-m1)*.37,-10.,8.)
    sample=np.clip(sample+delta,0,255)
away=ndi.distance_transform_edt(~valid)
u=np.clip(away/13,0,1)
u=u*u*(3-2*u)
blur=ndi.gaussian_filter(sample,(1.7,1.7,0))
model_rgb=np.rint(sample*(1-u[...,None])+blur*u[...,None]).clip(0,255).astype(np.uint8)
lift_new=lift.copy()
lift_new[active,:3]=model_rgb[active]
lift_new[~active,:3]=model_rgb[~active]
assert np.array_equal(lift_new[...,3],lift[...,3])

# Begin/rest override is mathematically hidden by the original stack.
guard=np.zeros((b-t,r-l),bool)
for k,d in rows.items():
    if d["order"]<=row["order"]:
        continue
    q0,q1,q2,q3=d["bbox"]
    overlap=(max(q0,l),max(q1,t),min(q2,r),min(q3,b))
    a,c,d2,e=overlap
    if a>=d2 or c>=e:
        continue
    q=np.asarray(Image.open(source/d["file"]).convert("RGBA"))
    guard[c-t:e-t,a-l:d2-l]|=(q[c-q1:e-q1,a-q0:d2-q0,3]==255)
rest_new=rest.copy()
guarded=guard&(rest[...,3]>0)&active
rest_new[guarded,:3]=model_rgb[guarded]
assert np.array_equal(rest_new[...,3],rest[...,3])
assert np.array_equal(rest_new[~guard],rest[~guard])
for loc in (out/"layers",out/"lift_rasters"):
    loc.mkdir(parents=True,exist_ok=True)
for q in meta["layers"]:
    name=q["id"]
    src=source/q["file"]; dst=out/"layers"/q["file"]
    if name=="pelvis":
        Image.fromarray(rest_new).save(dst)
        q["material_role"]="Visible still pixels and alpha from V007; GPT Image 2 garment registration only in guarded overlap"
    else:
        shutil.copy2(src,dst)
for name in ("leg_left_lift.png","leg_right_lift.png","lift_hem_alpha.json"):
    shutil.copy2(lift_root/name,out/"lift_rasters"/name)
Image.fromarray(lift_new).save(out/"lift_rasters/pelvis_lift.png")
union=lift_new.copy()
union[...,3]=np.maximum(lift_new[...,3],rest[...,3])
Image.fromarray(union).save(out/"layers/pelvis_contour_union_v008.png")
meta["texture_treatment"]="V008 generated original-style pale underlayer with V007 garment, skin and leg UV geometry"
(out/"layers/layers.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
topo=json.loads(json.dumps(meta))
for q in topo["layers"]:
    if q["id"]=="pelvis":
        q["file"]="pelvis_contour_union_v008.png"
(out/"layers/topology_inputs.json").write_text(json.dumps(topo,ensure_ascii=False,indent=2),encoding="utf-8")

def composite(folder):
    stacked=Image.new("RGBA",canvas)
    for a in meta["layers"]:
        stacked.alpha_composite(Image.open(folder/a["file"]).convert("RGBA"),dest=tuple(a["bbox"][:2]))
    return stacked
old_flat=composite(source)
new_flat=composite(out/"layers")
changes=np.any(np.asarray(old_flat)!=np.asarray(new_flat),axis=2)
assert not np.any(changes),"Visible resting art drift"
new_flat.save(out/"layers_composite.png")
croprect=(629,180,968,375)

def exposed(pixels,folder):
    comp=Image.new("RGBA",canvas)
    for k in ("skirt_back","pelvis","leg_left","leg_right","torso"):
        q=rows[k]
        if k=="pelvis":
            layer=Image.fromarray(pixels)
        elif k.startswith("leg_"):
            layer=Image.open(folder/(k+"_lift.png")).convert("RGBA")
        else:
            layer=Image.open(source/q["file"]).convert("RGBA")
        comp.alpha_composite(layer,dest=tuple(q["bbox"][:2]))
    return comp.crop(croprect)
proof=Image.new("RGBA",(1200,520),(38,50,63,255))
d=ImageDraw.Draw(proof)
ft=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",15)
views=[(donorImage.copy(),"Model donor"),(src_lift.copy(),"V007 exposed cloth"),
       (Image.fromarray(lift_new),"V008 registered cloth"),
       (old_flat.crop(croprect),"V007 original rest"),(new_flat.crop(croprect),"V008 unchanged rest"),
       (exposed(lift_new,out/"lift_rasters"),"V008 uncovered fit")]
for i,(im,label) in enumerate(views):
    x=i%3*400
    y=i//3*255
    d.text((x+12,y+12),label,fill="white",font=ft)
    im.thumbnail((371,209),Image.Resampling.LANCZOS)
    proof.alpha_composite(im.convert("RGBA"),dest=(x+12+(370-im.width)//2,y+34))
proof.save(out/"registered_underlayer_proof.png")
report={
    "source_blender_canvas":list(canvas),"mesh_bbox_unchanged":list(row["bbox"]),
    "model_label":cfg.get("submitted_model_id","unverified"),"donor_sha256":hashfile(args.donor),
    "reference_file":cfg.get("reference_file",None),
    "registration_landmarks":len(target),"direct_registered_model_px":int(direct.sum()),
    "lift_active_px":int(active.sum()),"fraction_of_active_lift_from_model_direct":known_model_frac,
    "recolored_overlaps_rest_px":int(guarded.sum()),"visible_rest_rgba_changed_px":int(changes.sum()),
    "static_pelvis_alpha_same":True,"lift_pelvis_alpha_same":True,"leg_and_other_source_images_same":True,
    "source_manifest_sha256":hashfile(source/"layers.json"),"new_manifest_sha256":hashfile(out/"layers/layers.json"),
    "new_pelvis_lift_sha256":hashfile(out/"lift_rasters/pelvis_lift.png"),
}
(out/"registration_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))

