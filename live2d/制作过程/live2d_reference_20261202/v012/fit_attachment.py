"""Fit the direct source cutouts to existing UVs and seal PSD source layers."""
from pathlib import Path
from shutil import copyfile
import hashlib,json,sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import cv2
import numpy as np
from scipy import ndimage as ndi
prior=root.parent/"v011/source"
base=root.parent/"v010/source"
manifest=json.loads((prior/"layers.json").read_text("utf8"))
base_rows={q["id"]:q for q in json.loads((base/"layers.json").read_text("utf8"))["layers"]}
cfg=json.loads((root/"registration.json").read_text("utf8"))
qa=json.loads((root/"extraction_qa.json").read_text("utf8"))
sx,sy,*_=qa["source_crop_bbox"]
m=np.array(cfg["matrix"],float)
out=root/"source"
out.mkdir(exist_ok=True)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
body_base=(941,1672)
hip_bbox=next(q["bbox"] for q in manifest["layers"] if q["id"]=="pelvis_left")
x0,y0,x1,y1=hip_bbox
uvm=m.copy()
uvm[:,2]+=m[:,:2]@np.array([sx,sy])-np.array([x0,y0])
def registered(side):
    tex=np.array(Image.open(root/"cutouts"/f"{side}_source_canvas.png").convert("RGBA"))
    # RGB stays in the direct donor, with edge color padded only outside
    # the alpha. This prevents fringe color from being interpolated inward.
    rgb=cv2.warpAffine(tex[:,:,:3],uvm,(x1-x0,y1-y0),
                        flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    a=cv2.warpAffine(tex[:,:,3],uvm,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)
    return np.dstack((rgb,a))
atlases={a:registered(a) for a in ("left","right","joined")}
union=atlases["joined"][:,:,3]
allow=np.zeros(body_base,np.uint8)
allow[y0:y1,x0:x1]=union
atlas_support=np.zeros(body_base,float)
atlas_support[y0:y1,x0:x1]=ndi.distance_transform_edt(union>155)
# Use the unobscured same-attachment upper thigh contours to repair the old
# skirt-shaped erasures in the leg mattes. Retain existing mesh triangles.
from PIL import ImageDraw
source_rgb=np.array(Image.open(cfg["source_file"]).convert("RGB"))
dH,dW=source_rgb.shape[:2]
R,G,B=source_rgb.astype(np.int16).transpose(2,0,1)
green=G-np.maximum(R,B)
foreground_gate=np.clip((11.-green)/20.,0,1)
# Use the adjacent colors on the supplied thigh when the JPEG's edge is
# mixed with the green screen. Whole skin colors away from the matte stay.
spill=(green>-8)&(R<245)
valid_skin=(R>G+18)&(G>67)&(B>65)
indices=ndi.distance_transform_edt(~valid_skin,return_indices=True,return_distances=False)
skin_rgb=source_rgb.copy()
skin_rgb[spill]=source_rgb[indices[0][spill],indices[1][spill]]
skin_paths={
    "left":[(713,224),(715,237),(723,255),(734,269),(750,287),(765,303),
             (774,321),(780,330),(778,345),(774,361),(760,377),(689,373),
             (658,363),(661,340),(666,313),(673,286),(682,262),(696,243)],
    "right":[(784,301),(786,289),(795,274),(807,264),(823,254),(846,247),
              (869,245),(888,250),(904,258),(914,274),(918,288),(917,308),
              (924,327),(931,350),(937,369),(945,390),(943,404),(875,426),
              (844,417),(825,402),(813,380),(802,352),(794,330),(786,315)],
}
yy,xx=np.mgrid[:941,:1672]
masks={}
for key,poly in skin_paths.items():
    im=Image.new("L",(dW*2,dH*2))
    ImageDraw.Draw(im).polygon([(x*2,y*2) for x,y in poly],fill=255)
    native=np.asarray(im.resize((dW,dH),Image.Resampling.LANCZOS))
    native=np.rint(native*foreground_gate).astype(np.uint8)
    mapped=cv2.warpAffine(native,m,(1672,941),flags=cv2.INTER_LINEAR)
    taper=np.clip(((362. if key=="left" else 390.)-yy)/(28. if key=="left" else 39.),0,1)
    masks[key]=np.rint(mapped*taper).astype(np.uint8)
registered_source=cv2.warpAffine(skin_rgb,m,(1672,941),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
geo=json.loads((root/"uv_carriers_at_rest.json").read_text("utf8"))
def projected(g):
    board=np.zeros(body_base,np.uint8)
    points=np.asarray(g["points"])
    for f in g["faces"]:
        cv2.fillConvexPoly(board,np.rint(points[f]*4).astype(np.int32),255,shift=2)
    return board
surface={k:projected(g) for k,g in geo.items()}
# Where the old thigh topology stops before the interior source skin contour,
# retain the matching pixels on the existing hip surface below the thighs.
for side in ("left","right"):
    skin=masks[side]
    foothold=ndi.distance_transform_edt(surface["leg_"+side]>=128)
    edge_hold=np.clip((5.-foothold)/4.5,0,1)
    out_of_legs=(edge_hold*skin)[y0:y1,x0:x1]
    available=(surface["pelvis"][y0:y1,x0:x1]>0)
    put=(out_of_legs*(1-union.astype(float)/255.)*available)/255.
    bg=registered_source[y0:y1,x0:x1].astype(float)
    art=atlases[side]
    front=art[:,:,3].astype(float)/255
    bkg=put*(1-front)
    cover=front+bkg
    art[:,:,:3]=np.rint(np.divide(art[:,:,:3]*front[:,:,None]+bg*bkg[:,:,None],cover[:,:,None],
                    where=cover[:,:,None]>0,out=art[:,:,:3].astype(float).copy())).clip(0,255).astype(np.uint8)
    art[:,:,3]=np.rint(cover*255).astype(np.uint8)
changes={}
for row in manifest["layers"]:
    n=row["id"]
    if n in {"pelvis_left","pelvis_right"}:
        side=n.split("_")[1]
        row["file"]=f"{n}_v012.png"
        row["name"]="左胯｜原图直拆" if side=="left" else "右胯｜原图直拆"
        Image.fromarray(atlases[side]).save(out/row["file"])
    elif n in {"leg_left","leg_right"}:
        predecessor=base_rows[n]
        lx,ty,rx,by=row["bbox"]
        base_cover=allow[ty:by,lx:rx]
        dist=atlas_support[ty:by,lx:rx]
        # Preserve a tiny overlap with the thigh at the sewn edge.
        # Only opaque interior garment replaces the previous skin matte.
        factor=np.clip((base_cover.astype(float)-190)/62,0,1)*np.clip((dist-1.0)/1.7,0,1)
        details={}
        for mode,key,source_hash in (("base","file","texture_sha256"),("lift","v010_lift_alpha","v010_lift_alpha_sha256")):
            image=np.array(Image.open(base/predecessor[key]).convert("RGBA"))
            nextimg=image.copy()
            side=n.split("_")[1]
            donor=masks[side][ty:by,lx:rx].astype(float)/255
            update=donor*(1-factor)
            donorcolor=registered_source[ty:by,lx:rx]
            nextimg[:,:,:3]=np.rint(image[:,:,:3]*(1-update[:,:,None])+donorcolor*update[:,:,None]).astype(np.uint8)
            nextimg[:,:,3]=np.rint(np.maximum(image[:,:,3],255*donor)*(1-factor)).astype(np.uint8)
            assert np.array_equal(nextimg[max(408-ty,0):],image[max(408-ty,0):])
            row[key]=f"{n}_v012_{mode}.png"
            Image.fromarray(nextimg).save(out/row[key])
            row[source_hash]=digest(out/row[key])
            details[mode]=int(np.count_nonzero(nextimg[:,:,3]!=image[:,:,3]))
        changes[n]=details
    else:
        copyfile(prior/row["file"],out/row["file"])
    row["texture_sha256"]=digest(out/row["file"])
manifest["hip_art_source"]="new full original JPEG cutouts"
manifest["hip_art_sha256"]=cfg["source_sha256"]
manifest["texture_treatment"]="V012 direct bilateral cutouts from latest supplied image, original waist/leg openings and existing pelvis UVs."
target=out/"layers.json"
target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
report={"manifest_sha256":digest(target),"same_existing_layer_count":len(manifest["layers"]),
        "source_jpeg_thigh_join":changes,"hip_uv_bbox":hip_bbox,"source_sha256":cfg["source_sha256"]}
(root/"art_fit_report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))

