"""Register redesigned cloth as two freely editable source layers on one hip surface."""
import hashlib
import json
from pathlib import Path
from shutil import copyfile
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as ndi

prior=root.parent/"v010/source"
old=json.loads((prior/"layers.json").read_text("utf8"))
keys={q["id"]:q for q in old["layers"]}
hips=keys["pelvis"]
l,t,r,b=hips["bbox"]
w,h=r-l,b-t
out=root/"source"
out.mkdir(exist_ok=True)
raw_path=root/"image2/hip_panel_image2.png"
if not raw_path.is_file() and "--preview" in sys.argv:
    raw_path=root.parent/"v008/image2/ivory_costume_panel_image2.png"
new_model_input = raw_path.parent.parent == root
art=np.array(Image.open(raw_path).convert("RGBA"))
rgb=art[:,:,:3].astype(float)
pr,pg,pb=rgb.transpose((2,0,1))
support = (art[:,:,3]>=160)&~((pg>pr+18)&(pb>pr+23))
labels,n=ndi.label(support)
sizes=np.bincount(labels.ravel())
sizes[0]=0
support=ndi.binary_fill_holes(labels==np.argmax(sizes))
support=ndi.binary_opening(support,iterations=2)
# The generated openings include a visible far-side return. The costume
# faces on this puppet use the same light as the legs, so transfer only the
# external cloth face when mapping each panel into the UV envelope.
if new_model_input:
    front_outline=np.array([
        (142,409),(164,403),(193,407),(228,425),(267,452),(304,495),
        (343,548),(390,596),(433,636),(477,679),(516,724),(535,743),
        (551,709),(575,675),(616,636),(659,609),(707,582),(756,563),
        (801,556),(845,555),(882,562),(913,577),
    ],dtype=float)
    raw_limit=np.interp(np.arange(art.shape[1]),front_outline[:,0],front_outline[:,1])
    support &= np.arange(art.shape[0])[:,None] <= raw_limit[None,:]
assert support.sum()>80000,(raw_path,support.sum())
rows,cols=np.nonzero(support)
dr0,dr1,dc0,dc1=rows.min(), rows.max(),cols.min(),cols.max()

def path(points):
    pts=np.array(points,float)
    draw=[]
    for i in range(len(pts)):
        p0,p1,p2,p3=(pts[(i+j)%len(pts)] for j in (-1,0,1,2))
        for s in np.arange(16)/16:
            draw.append(.5*((2*p1)+(-p0+p2)*s+(2*p0-5*p1+4*p2-p3)*s*s+(-p0+3*p1-3*p2+p3)*s*s*s))
    return draw

def make_mask(points):
    scale=4
    surface=Image.new("L",(w*scale,h*scale))
    ImageDraw.Draw(surface).polygon([((x-l)*scale,(y-t)*scale) for x,y in path(points)],fill=255)
    return np.array(surface.resize((w,h),Image.Resampling.LANCZOS))

outline=[
    (680,247),(687,227),(707,212),(733,204),(760,202),(790,204),
    (822,213),(854,224),(884,241),(904,259),(919,283),(924,312),
    (918,321),(903,313),(889,303),(871,295),(852,293),(831,298),
    (814,307),(800,320),(788,337),(780,332),
    (769,320),(757,309),(742,298),(725,284),
    (710,272),(692,262),(683,257),
]
a=make_mask(outline)
yy,xx=np.mgrid[t:b,l:r]
canvas_alpha=np.array(Image.open(root.parent/"v010/final_renders/frame_01.png").convert("RGBA"))[t:b,l:r,3]
a=np.minimum(a,canvas_alpha)

def tips(mask,columns):
    bottom=[]
    top=[]
    for x in columns:
        nz=np.flatnonzero(mask[:,x])
        if nz.size:
            top.append((x,nz[0]))
            bottom.append((x,nz[-1]))
    return np.array(top),np.array(bottom)
dl,dh=tips(support,range(art.shape[1]))
tl,th=tips(a>144,range(w))
seam=np.interp(yy,[200,223,253,280,308,340],[789,783,775,775,781,790])
seam_uv=np.interp(yy,[200,223,252,280,309,340],[.485,.475,.455,.443,.449,.478])
raw_u=np.clip((xx-681)/(923-681),0,1)
pivot=np.clip((seam-681)/(923-681),.15,.85)
map_u=np.where(raw_u<pivot,seam_uv*raw_u/pivot,seam_uv+(1-seam_uv)*(raw_u-pivot)/(1-pivot))
raw_x=dc0+4+(dc1-dc0-8)*map_u
t0=np.interp(xx-l,tl[:,0],tl[:,1])+t
t1=np.interp(xx-l,th[:,0],th[:,1])+t
ratio=np.clip((yy-t0)/np.maximum(15,t1-t0),0,1)
mate0=np.interp(raw_x,dl[:,0],dl[:,1])+3
mate1=np.interp(raw_x,dh[:,0],dh[:,1])-3
raw_y=mate0+(mate1-mate0)*ratio
nearest=ndi.distance_transform_edt(~support,return_distances=False,return_indices=True)
data=rgb[nearest[0],nearest[1]]
sample=np.stack([ndi.map_coordinates(data[:,:,i],[raw_y,raw_x],order=1,mode="nearest")
                for i in range(3)],axis=2)

# Match the established mauve value range while keeping the artist model's
# folds and narrow center stitching. No grain or baked leg shadow is added.
shade=sample@np.array([.22,.70,.08])
mid=np.median(shade[a>=250])
spread=max(12,float(np.percentile(shade[a>=250],90)-np.percentile(shade[a>=250],10)))
color=np.array([193,167,185],float)+(shade-mid)[:,:,None]*(.68 if spread>=32 else .86)
color+=np.clip(sample-sample.mean(axis=2)[:,:,None],-35,35)*.19
# A narrow trim belongs wholly inside the opaque fabric. Center highlight
# and shadow are subpixel and share the same continuous underlying image.
inside=ndi.distance_transform_edt(a>=128)
band=np.exp(-((inside-2.4)/1.05)**2)*np.clip((yy-244)/35,0,1)
soft=np.exp(-((xx-seam)/1.65)**2)*np.clip((yy-210)/20,0,1)
glint=np.exp(-((xx-seam+1.6)/1.6)**2)*np.clip((yy-213)/35,0,1)
color+=band[:,:,None]*np.array([12,9,12])-soft[:,:,None]*np.array([11,12,10])+glint[:,:,None]*3.0
left_volume=4.5*np.exp(-((xx-722)/39)**2-((yy-240)/30)**2)
right_volume=5.0*np.exp(-((xx-840)/51)**2-((yy-253)/40)**2)
color+=(left_volume+right_volume)[:,:,None]
color=np.rint(np.clip(color,0,255)).astype(np.uint8)

# Both masks are opaque through a narrow common seam. This overlap keeps the
# joint continuous and preserves the original depth below the thigh sheets.
right_factor=np.clip((xx-seam+1.3)/2.6,0,1)
left_factor=(xx<seam+2.7).astype(float)
for key,factor in (("pelvis_left",left_factor),("pelvis_right",right_factor)):
    layer=np.dstack((color,np.rint(a*factor).astype(np.uint8)))
    Image.fromarray(layer).save(out/f"{key}_v011.png")
Image.fromarray(np.dstack((color,a))).save(root/"resolved_hip_art.png")
base_skin_changes={}
new=[]
for entry in old["layers"]:
    k=entry["id"]
    if k=="pelvis":
        for side,label in (("left","左胯｜独立内搭面"),("right","右胯｜独立内搭面")):
            key="pelvis_"+side
            q={"id":key,"name":label,"group":"臀部","pivot":entry["pivot"],"order":len(new),
               "bbox":entry["bbox"],"file":f"{key}_v011.png","mesh_container":"pelvis",
               "texture_sha256":hashlib.sha256((out/f"{key}_v011.png").read_bytes()).hexdigest()}
            new.append(q)
        continue
    q=entry.copy()
    q["order"]=len(new)
    if k in {"leg_left","leg_right"}:
        x0,y0,x1,y1=q["bbox"]
        support=np.zeros((941,1672),np.uint8)
        support[t:b,l:r]=a
        cloth=support[y0:y1,x0:x1]
        # The joint trough is shared by exactly the same source positions in
        # both pose mattes. Skin covers the soft boundary of the hip panel.
        hold=np.clip((cloth.astype(float)-176)/72,0,1)
        side_x=np.arange(x0,x1)[None,:]
        side_y=np.arange(y0,y1)[:,None]
        seam_local=np.interp(side_y[:,0],[200,223,253,280,308,340],[789,783,775,775,781,790])[:,None]
        if k=="leg_left": side_gate=np.clip((seam_local+9-side_x)/15,0,1)
        else: side_gate=np.clip((side_x-seam_local+10)/15,0,1)
        hole=hold*side_gate
        original_file=q["file"]
        original_alt=q["v010_lift_alpha"]
        changes={}
        for suffix,source in (("base",original_file),("lift",original_alt)):
            f=f"{k}_v011_{suffix}.png"
            pixels=np.array(Image.open(prior/source).convert("RGBA"))
            alpha=pixels[:,:,3].copy()
            pixels[:,:,3]=np.rint(alpha*(1-hole)).astype(np.uint8)
            assert np.array_equal(pixels[max(408-y0,0):],np.array(Image.open(prior/source).convert("RGBA"))[max(408-y0,0):])
            changes[suffix]=int(np.count_nonzero(alpha!=pixels[:,:,3]))
            Image.fromarray(pixels).save(out/f)
            q["file" if suffix=="base" else "v010_lift_alpha"]=f
        q["texture_sha256"]=hashlib.sha256((out/q["file"]).read_bytes()).hexdigest()
        q["v010_lift_alpha_sha256"]=hashlib.sha256((out/q["v010_lift_alpha"]).read_bytes()).hexdigest()
        base_skin_changes[k]=changes
    else:
        copyfile(prior/q["file"],out/q["file"])
    new.append(q)
old["layers"]=new
old["texture_treatment"]="V011 bilateral costume and independent layer source, preserved existing pelvis mesh and depth."
old["hip_art_model"]="gpt-image-2"
old["hip_art_sha256"]=hashlib.sha256(raw_path.read_bytes()).hexdigest()
(out/"layers.json").write_text(json.dumps(old,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
report={"new_model_input":new_model_input,"donor_box":[int(dc0),int(dr0),int(dc1)+1,int(dr1)+1],
        "cloth_opaque_area":int(np.count_nonzero(a>=128)),
        "original_leg_rgba_lower_408_unchanged":True,"alpha_only_joins":base_skin_changes,
        "sources":len(new),"mesh_container":"pelvis","manifest_sha256":hashlib.sha256((out/"layers.json").read_bytes()).hexdigest()}
(root/"art_build_report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))
