from pathlib import Path
from PIL import Image
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt
roles=json.loads((o/"投影.json").read_text("utf-8"))
role="torso"
p=roles[role]
assert p["image"]=="live2d_parts_atlas_v034.png"
atlas=np.asarray(Image.open(o/p["image"]).convert("RGBA")).copy()
orig=atlas.copy()
l,t,r,b=json.loads((o.parent/"v034/layout_v034.json").read_text("utf-8"))[role]["tile"]
factor=6
yy,xx=np.mgrid[:(b-t)*factor,:(r-l)*factor].astype(np.float32)
tex=np.stack((l+(xx+.5)/factor,t+(yy+.5)/factor),axis=-1)
screen=np.full_like(tex,np.nan)
pre=np.asarray(p["screen"],np.float64)[:,:2]
for ids,uvs in p["triangles"]:
    tri=np.asarray(uvs,np.float64)
    tri[:,1]=1-tri[:,1]
    tri*=1024
    matrix=np.column_stack((tri,np.ones(3)))
    if abs(np.linalg.det(matrix))<1e-5:
        continue
    lo=np.maximum(0,np.floor((tri.min(0)-[l,t])*factor).astype(int)-1)
    hi=np.minimum([tex.shape[1],tex.shape[0]],np.ceil((tri.max(0)-[l,t])*factor).astype(int)+1)
    px=slice(lo[0],hi[0]);py=slice(lo[1],hi[1])
    canvas=tex[py,px]
    X=np.concatenate((canvas,np.ones((*canvas.shape[:2],1))),axis=2)
    bary=X@np.linalg.inv(matrix)
    within=np.min(bary,axis=2)>-.00001
    projected=bary@pre[list(ids)]
    screen[py,px][within]=projected[within]
missing=np.isnan(screen[...,0])
dist,near=distance_transform_edt(missing,return_indices=True)
screen[missing]=screen[near[0][missing],near[1][missing]]
x=screen[...,0];y=screen[...,1]
edge=PchipInterpolator([905,910,914,917,920,923,926,930,934],
                       [206,202,199.3,197.8,195.9,193.9,191.3,187.9,184.0])
def smooth(lo,hi,val):
    z=np.clip((val-lo)/(hi-lo),0,1)
    return z*z*(3-2*z)
# Trim only the old triangular remnant. The new boundary meets the original
# ruffle on the right and the shoulder strap on the left.
trim=smooth(-.35,.7,edge(np.clip(x,905,934))-y)*smooth(906,911,x)*(1-smooth(927.7,932,x))
trim*=smooth(177,182,y)
trim[dist>2.5*factor]=0
matte=trim.reshape(b-t,factor,r-l,factor).mean(axis=(1,3))
patch=atlas[t:b,l:r]
patch[...,3]=np.uint8(np.rint(patch[...,3]*(1-matte)))
diff=orig[...,3]!=atlas[...,3]
indices=np.argwhere(diff)
assert 20<=len(indices)<1000
assert not (orig[...,:3]!=atlas[...,:3]).any()
assert np.all(orig[...,3]>=atlas[...,3])
target=o/"live2d_parts_atlas_v035.png"
Image.fromarray(atlas,"RGBA").save(target,optimize=True)
print(len(indices),indices.min(0).tolist(),indices.max(0).tolist())
(o/"遮挡修正.json").write_text(json.dumps({"image":target.name,"role":role,
    "source":p["image"],"alpha_pixels":len(indices),"texture_bounds_yx":[indices.min(0).tolist(),indices.max(0).tolist()]},
    ensure_ascii=False,indent=2),"utf-8")
