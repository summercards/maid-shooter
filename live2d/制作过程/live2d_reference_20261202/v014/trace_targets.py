from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy import ndimage as ni
cache=json.loads((root/"screen_uv_anchors.json").read_text("utf8"))
render=root.parent/"v013/final_renders/layers"
def texture_to(plate,xy):
    P=np.asarray(plate["p"])
    U=np.asarray(plate["uv"])
    for tri in plate["tris"]:
        a,b,c=P[tri]
        if np.any(xy<np.min([a,b,c],axis=0)-.1) or np.any(xy>np.max([a,b,c],axis=0)+.1):
            continue
        M=np.column_stack((b-a,c-a))
        det=np.linalg.det(M)
        if abs(det)<1e-7:continue
        t=np.linalg.solve(M,xy-a)
        if min(t[0],t[1],1-t.sum())>=-.001:
            A,B,C=U[tri]
            return A+(B-A)*t[0]+(C-A)*t[1]
for name,frame,region in (("leg_right",4,(742,350,779,377)),
                          ("skirt_lace",4,(607,305,680,368)),
                          ("skirt_lace_back",4,(607,305,680,368)),
                          ("skirt_front",3,(875,372,956,461))):
    im=np.array(Image.open(render/f"{name}_{frame:02}.png").convert("RGBA"))
    l,t,r,b=region
    alpha=im[t:b,l:r,3]>=130
    tag,n=ni.label(alpha)
    areas=np.bincount(tag.ravel())
    pts=[]
    for i in range(1,n+1):
        if areas[i]==0:continue
        y,x=np.nonzero(tag==i)
        bounds=[int(l+x.min()),int(t+y.min()),int(l+x.max()),int(t+y.max())]
        sample=[(l+x[k],t+y[k]) for k in range(0,len(x),max(1,len(x)//16))]
        uv=np.array([uv for p in sample if (uv:=texture_to(cache[f"{name}_{frame:02}"],p)) is not None])
        if uv.size:
            pts.append({"screen_bounds":bounds,"samples":len(x),"uv_sample_box":[uv.min(axis=0).round(1).tolist(),uv.max(axis=0).round(1).tolist()]})
    print(name,pts)
leg=cache["leg_right_04"]
for X in (754,758,762,767,772):
    for Y in (354,360,363,368):
        here=np.asarray([X,Y])
        fit=texture_to(leg,here)
        if fit is not None:
            im=np.array(Image.open(render/"leg_right_04.png").convert("RGBA"))
            print(X,Y,fit.round(1),im[Y,X].tolist())
