"""Trace the source garment edges and split along its visible center stitch."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
import numpy as np

cfg=json.loads((root/"registration.json").read_text("utf8"))
source=Image.open(cfg["source_file"]).convert("RGB")
bounds=(704,195,932,340)
x0,y0,x1,y1=bounds
w,h=x1-x0,y1-y0
rgb=np.array(source.crop(bounds))
outline=[
    # Waist and outer right edge.
    (715.0,222.6),(729.0,213.0),(745.1,206.7),(763.0,203.9),(779.0,204.5),
    (792.8,208.0),(810.0,208.7),(826.3,207.3),(844.1,204.5),(859.8,206.1),
    (876.0,212.3),(891.4,222.1),(903.4,233.2),(913.6,246.3),(919.4,259.8),
    (922.9,277.6),(922.4,292.5),(918.5,307.3),(916.9,310.0),
    # Right leg opening and the lower center of the original cloth.
    (917.0,297.6),(914.2,281.7),(907.0,266.7),(896.1,256.7),(882.8,250.0),
    (867.5,247.0),(851.3,247.9),(834.0,251.6),(817.0,258.2),(802.3,268.0),
    (791.8,280.1),(785.5,292.5),(783.5,302.5),(786.2,312.6),(794.4,321.4),
    (798.2,327.6),(795.9,329.2),(787.2,328.9),(780.8,331.0),
    # Left leg opening follows the dark original piping.
    (776.7,323.4),(772.2,314.5),(765.2,303.3),(756.1,291.8),(745.7,280.6),
    (735.8,269.2),(726.1,256.9),(718.8,242.5),(715.1,230.3),
]
seam_controls=[(209,796.5),(219,788.9),(232,781.8),(246,777.8),(260,774.6),
               (276,773.3),(289,774.2),(303,777.2),(317,783.3),(330,790.0)]
def smooth_loop(points):
    p=np.asarray(points,float)
    ret=[]
    for i in range(len(p)):
        c0,c1,c2,c3=(p[(i+j)%len(p)] for j in (-1,0,1,2))
        for s in np.arange(20)/20:
            ret.append(.5*(2*c1+(-c0+c2)*s+(2*c0-5*c1+4*c2-c3)*s*s+(-c0+3*c1-3*c2+c3)*s*s*s))
    return np.array(ret)
curve=smooth_loop(outline)
N=8
matte=Image.new("L",(w*N,h*N))
ImageDraw.Draw(matte).polygon([((x-x0)*N,(y-y0)*N) for x,y in curve],fill=255)
alpha=np.array(matte.resize((w,h),Image.Resampling.LANCZOS))
r,g,b=rgb.astype(np.int16).transpose(2,0,1)
green=g-np.maximum(r,b)
spill=(green>12)&(alpha>0)
alpha=alpha.copy()
alpha[green>=34]=0
y_mesh,x_mesh=np.mgrid[y0:y1,x0:x1]
edge_distance=ndi.distance_transform_edt(alpha>=115)
olive=(g>=r-10)&(g>b+15)
tip=((y_mesh>=323)&(x_mesh>=768)&(x_mesh<=804))
crest=(y_mesh<217)&(edge_distance<=2.6)
unclean=(alpha>0)&((green>12)|((tip|crest)&olive&(edge_distance<=3.2)))
valid=(alpha>=170)&(green<=6)&~unclean
iso=rgb.copy()
if np.any(unclean):
    near=ndi.distance_transform_edt(~valid,return_indices=True,return_distances=False)
    iso[unclean]=rgb[near[0][unclean],near[1][unclean]]
# Keep just the continuous sewn material, with a soft antialiased fringe.
labels,_=ndi.label(alpha>=110)
counts=np.bincount(labels.ravel())
counts[0]=0
keep=labels==np.argmax(counts)
alpha[(alpha>0)&~ndi.binary_dilation(keep,iterations=3)]=0
row,col=np.mgrid[y0:y1,x0:x1]
seam=np.array(seam_controls)
cut=PchipInterpolator(seam[:,0],seam[:,1],extrapolate=False)(np.clip(row,seam[0,0],seam[-1,0]))
f=np.clip((col-cut+1.55)/3.1,0,1)
f=f*f*(3-2*f)
full=alpha.astype(float)/255
right=full*f
left=np.divide(full-right,1-right,out=np.zeros_like(full),where=right<.99999)
out=root/"cutouts"
out.mkdir(exist_ok=True)
src_boxes={}
for k,a in (("left",left),("right",right),("joined",full)):
    opa=np.rint(a*255).astype(np.uint8)
    Image.fromarray(np.dstack((iso,opa))).save(out/f"{k}_source_canvas.png")
    ys,xs=np.nonzero(opa>0)
    box=(max(0,xs.min()-2),max(0,ys.min()-2),min(w,xs.max()+3),min(h,ys.max()+3))
    l,t,r,b=map(int,box)
    Image.fromarray(np.dstack((iso[t:b,l:r],opa[t:b,l:r]))).save(out/f"{k}_hip.png")
    src_boxes[k]=[x0+l,y0+t,x0+r,y0+b]
la=np.rint(left*255).astype(np.uint8)
ra=np.rint(right*255).astype(np.uint8)
joint=ra.astype(float)+la.astype(float)*(1-ra.astype(float)/255)
grain_error=float(np.max(np.abs(joint-alpha)))
assert grain_error<=1.1
assert all(ndi.label(channel>=110)[1]==1 for channel in (la,ra,alpha))
assert np.count_nonzero((alpha>=110)&(iso[:,:,1].astype(np.int16)-np.maximum(iso[:,:,0],iso[:,:,2])>12))==0
assert np.array_equal(iso[(alpha>=240)&~unclean],rgb[(alpha>=240)&~unclean])
report={"source_crop_bbox":bounds,"tight_boxes":src_boxes,"alpha_components_per_side":[1,1],
        "color_exact_on_uncontaminated_cloth":True,"color_fringe_despill_pixels":int(unclean.sum()),
        "alpha_composite_rejoin_max_error_255":grain_error,"pixels_of_safety_overlap":int(np.count_nonzero((la>90)&(ra>90)))}
(root/"extraction_qa.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))

canvas=Image.new("RGB",(972,256),"#182431")
d=ImageDraw.Draw(canvas)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
for i,(asset,heading) in enumerate((("left","左胯 · 原图拆件"),("right","右胯 · 原图拆件"),("joined","左右合成"))):
    x=18+i*320
    layer=Image.open(out/f"{asset}_source_canvas.png").convert("RGBA")
    dark=Image.new("RGBA",layer.size,"#39485b")
    dark.alpha_composite(layer)
    panel=dark.convert("RGB").resize((304,194),Image.Resampling.LANCZOS)
    canvas.paste(panel,(x,47))
    d.text((x,15),heading,font=font,fill="#edf3ff")
canvas.save(root/"cutouts_source_v012.png",optimize=True)
