from pathlib import Path
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
base=out.parents[2]
raw=json.loads((out.parent/"v027/projected_v025.json").read_text())
mesh=raw["parts"]
atlas=np.array(Image.open(base/"live2d_reference_atlas_v023.png").convert("RGBA"),np.float32)/255
roi=(602,195,885,427)
stack=["skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge"]
xy=np.stack(np.meshgrid(np.arange(roi[0],roi[2])+.5,np.arange(roi[1],roi[3])+.5),axis=-1)
def raster(k, points, uv=None, tex=None, want_map=False):
    x=np.asarray(points,dtype=float)[:,:2]
    t=atlas if tex is None else tex
    uv=np.asarray(mesh[k]["uv"] if uv is None else uv,dtype=float)
    p=np.full(xy.shape,-3,dtype=np.float32)
    for a,b,c in mesh[k]["triangles"]:
        edge=np.stack([x[b]-x[a],x[c]-x[a]],-1)
        if abs(np.linalg.det(edge))<1e-6:continue
        lo=np.maximum(np.floor(x[[a,b,c]].min(0)).astype(int)-np.asarray(roi[:2]),0)
        hi=np.minimum(np.ceil(x[[a,b,c]].max(0)).astype(int)-np.asarray(roi[:2])+1,[p.shape[1],p.shape[0]])
        if np.any(lo>=hi):continue
        region=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        bary=(xy[region]-x[a])@np.linalg.inv(edge).T
        hit=(bary>=-0.00004).all(axis=-1)&(bary.sum(axis=-1)<=1.00004)
        p[region][hit]=(uv[a]+bary[hit]@np.stack([uv[b]-uv[a],uv[c]-uv[a]],0))-.5
    return p if want_map else cv2.remap(t,p,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def compose(f, tex=None, pos=None):
    layers={k:raster(k,raw["motion"][f"{f:.2f}"][k] if pos is None else pos.get(k,raw["motion"][f"{f:.2f}"][k]),tex=tex) for k in stack}
    im=np.full((*xy.shape[:2],3),.235,dtype=np.float32)
    for t in layers.values():
        a=t[...,3:]
        im=t[...,:3]*a+im*(1-a)
    return Image.fromarray(np.uint8(np.clip(im,0,1)*255+.5)),layers



