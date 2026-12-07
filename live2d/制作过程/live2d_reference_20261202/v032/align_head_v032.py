from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"_pydeps"))
import cv2
import numpy as np
from scipy.interpolate import RBFInterpolator
o=Path(__file__).resolve().parent
art=np.asarray(Image.open(o/"新头部原画.png").convert("RGBA"),dtype=np.float32)/255
# Sub-alpha at far image borders is a faint halo. Rescale the original alpha
# while preserving the narrow semi-opaque flyaway strands.
art[...,3]=np.clip((art[...,3]-10./255.)/(243./255.),0.,1.)
source=np.array([[755,26],[830,47],[1018,135],[1156,115],[1368,532],[1385,614],
    [1253,791],[1044,995],[1074,963],[1207,780],[1125,654],[873,641],[826,844],
    [703,951],[280,873],[106,650],[179,395],[270,282],[533,363],[770,486],
    [511,835],[340,757],[1119,866]],float)
pose=np.array([[590,57],[604,65],[652,81],[673,85],[719,167],[722,188],
    [692,227],[626,247],[646,252],[681,220],[666,195],[613,189],[606,226],
    [551,240],[495,225],[454,182],[476,138],[497,102],[539,121],[595,158],
    [534,220],[506,199],[658,235]],float)
match=json.loads((o/"reference_alignment.json").read_text("utf8"))
T=np.array(match["matrix"])
dest=pose@T[:,:2].T+T[:,2]
center=dest.mean(0)
span=130.
aff=np.linalg.lstsq(np.c_[dest,np.ones(len(dest))],source,rcond=None)[0]
r=source-np.c_[dest,np.ones(len(dest))]@aff
outside=np.array([[880,34],[1180,34],[1180,280],[880,280]],float)
solver=RBFInterpolator(np.vstack([dest,outside])/span,np.vstack([r,np.zeros((4,2))]),smoothing=.007,kernel="thin_plate_spline")
box=(913,58,1175,252)
SS=4
xx,yy=np.meshgrid(box[0]+(np.arange((box[2]-box[0])*SS)+.5)/SS,
                 box[1]+(np.arange((box[3]-box[1])*SS)+.5)/SS)
pts=np.stack([xx,yy],axis=-1).reshape(-1,2)
pix=(np.c_[pts,np.ones(len(pts))]@aff+solver(pts/span)).reshape(xx.shape+(2,)).astype(np.float32)
def mapped(rgba):
    part=rgba.copy()
    part[...,:3]*=part[...,3:]
    a=cv2.remap(part,pix,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    a[...,:3]/=np.maximum(a[...,3:],.001)
    return Image.fromarray(np.uint8(np.clip(a,0,1)*255+.5),"RGBA")
head=mapped(art)
head.save(o/"V032_整头对位.png",optimize=True)
np.savez_compressed(o/"registration_v032.npz",warp=pix,screen=np.array(box),factor=SS,source=source,target=dest)
uy,ux=np.gradient(pix[:,:,0]);vy,vx=np.gradient(pix[:,:,1]);d=uy*vx-ux*vy
assert np.all(d<0),"Registration field folds"
ref=Image.open(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-1df9bbd1-d424-4ba2-a9a5-b8d386a22225.png")
raw=np.asarray(ref.convert("RGB"))
flat=cv2.warpAffine(raw,np.float32(T),(1672,941))
ref=Image.fromarray(flat).crop(box)
hidden=Image.open(o/"before/head_hidden_01.png").convert("RGBA").crop(box).resize(head.size,Image.Resampling.LANCZOS)
prev=Image.open(o/"before/frame_01.png").convert("RGBA").crop(box)
full=Image.new("RGBA",head.size,(62,64,71,255))
full.alpha_composite(hidden);full.alpha_composite(head)
canvas=Image.new("RGB",(1260,362),(36,39,44))
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",17)
dr=ImageDraw.Draw(canvas)
for i,(a,name) in enumerate(((ref,"参考图换算到 Blender"),(prev,"V029 母版"),(full,"新头部整图对位"))):
    b=Image.new("RGBA",a.size,(61,64,71,255));b.alpha_composite(a.convert("RGBA"))
    b.thumbnail((407,310),Image.Resampling.LANCZOS)
    b=b.resize((407,int(b.height*407/b.width)),Image.Resampling.LANCZOS)
    canvas.paste(b.convert("RGB"),(i*420+6,6));dr.text((i*420+6,321),name,fill="white",font=font)
canvas.save(o/"alignment_v032.jpg",quality=97)
print("landmarks",len(source),"box",box,"min abs Jacobian",float(abs(d).min()))



