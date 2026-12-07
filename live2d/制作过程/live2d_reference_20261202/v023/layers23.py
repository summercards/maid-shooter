from pathlib import Path
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
base=out.parents[2]
raw=json.loads((out/"base_projection.json").read_text())
mesh=raw["meshes"]
atlas=np.array(Image.open(base/"live2d_reference_atlas_v018.png").convert("RGBA"), np.float32)/255
roi=(600,160,985,435)
stack=["skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge"]
colors=np.array([(120,36,62),(245,215,145),(235,135,185),(154,200,124),(123,190,220),(243,246,242),(146,30,49),(200,220,58)],dtype=np.float32)/255
xy=np.stack(np.meshgrid(np.arange(roi[0],roi[2])+.5,np.arange(roi[1],roi[3])+.5),axis=-1)
maps={}
def raster(k, points, uv=None, tex=None):
    x=np.asarray(points,dtype=float)[:,:2]
    t=atlas if tex is None else tex
    uv=np.asarray(mesh[k]["uv"] if uv is None else uv,dtype=float)
    p=np.full(xy.shape,-3,dtype=np.float32)
    for a,b,c in mesh[k]["triangles"]:
        edge=np.stack([x[b]-x[a],x[c]-x[a]],-1)
        d=np.linalg.det(edge)
        if abs(d)<1e-6:continue
        lo=np.maximum(np.floor(x[[a,b,c]].min(0)).astype(int)-np.asarray(roi[:2]),0)
        hi=np.minimum(np.ceil(x[[a,b,c]].max(0)).astype(int)-np.asarray(roi[:2])+1,[p.shape[1],p.shape[0]])
        if np.any(lo>=hi):continue
        region=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        bary=(xy[region]-x[a])@np.linalg.inv(edge).T
        hit=(bary>=-0.00004).all(axis=-1)&(bary.sum(axis=-1)<=1.00004)
        p[region][hit]=(uv[a]+bary[hit]@np.stack([uv[b]-uv[a],uv[c]-uv[a]],0))-.5
    return cv2.remap(t,p,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
def composition(frame,updates=None,tex=None):
    edits=updates or {}
    change=raw["motion"][str(frame)]
    layers={k:raster(k,edits.get(k,{}).get("p",change[k]),edits.get(k,{}).get("uv"),tex) for k in stack}
    vis=np.full(xy.shape[:2],-1)
    im=np.full((*xy.shape[:2],3),.235,dtype=np.float32)
    for n,(k,t) in enumerate(layers.items()):
        alpha=t[...,3:]
        im=t[...,:3]*alpha+im*(1-alpha)
        vis[alpha[...,0]>.5]=n
    return layers,vis,im
def RGB(im):
    return Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8))
def chart():
    cols=4
    panels=["ref_render","depth_ID","only_lace_F","only_lace_B","legs","right_leg","L_or_P","UV_ID"]
    dx,dy=xy.shape[1],xy.shape[0]
    c=Image.new("RGB",(cols*dx,(dy+19)*4),(58,60,64))
    for j,(i,option) in enumerate((f,k) for f in (1,6) for k in panels):
        q=raw["motion"][str(i)]
        layers,vis,im=composition(i)
        if option=="ref_render":
            p=Image.open(out.parent/("v022/renders_v022/frame_%02d.png"%i)).convert("RGB").crop(roi)
        elif option=="depth_ID": p=RGB(np.concatenate([colors,[[.24,.24,.24]]])[vis])
        elif option=="UV_ID": p=RGB(im)
        else:
            choices={"only_lace_F":["skirt_lace"],"only_lace_B":["skirt_lace_back"],
                     "legs":["pelvis","leg_left","leg_right"],"right_leg":["leg_right"],
                     "L_or_P":["pelvis","leg_left"]}[option]
            nums={option in ("legs","right_leg","L_or_P")}
            pix=np.full_like(im,.235)
            for k in choices:
                alpha=layers[k][...,3:]
                pix=layers[k][...,:3]*alpha+pix*(1-alpha)
            p=RGB(pix)
            if option in ("legs","right_leg","L_or_P"):
                d=ImageDraw.Draw(p)
                for k in choices:
                    for idx,(x,y,z) in enumerate(q[k]):
                        if y<370 and y>200:
                            d.ellipse((x-roi[0]-1,y-roi[1]-1,x-roi[0]+1,y-roi[1]+1),fill="#58fab9")
                            if option!="legs": d.text((x-roi[0]+1,y-roi[1]-7),str(idx),fill="#000000",stroke_width=1,stroke_fill="#e5f8e5")
        u,v=j%cols*dx,j//cols*(dy+19)
        c.paste(p,(u,v))
        ImageDraw.Draw(c).text((u+8,v+dy+1),f"{i} {option}",fill="white")
    c.save(out/"layer_diagnosis.jpg",quality=92)
if __name__=="__main__": chart()


