from pathlib import Path
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
base=out.parents[2]
raw=json.loads((out/"projection.json").read_text())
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
    layers={k:raster(k,raw["motion"][str(f)][k] if pos is None else pos.get(k,raw["motion"][str(f)][k]),tex=tex) for k in stack}
    im=np.full((*xy.shape[:2],3),.235,dtype=np.float32)
    for t in layers.values():
        a=t[...,3:]
        im=t[...,:3]*a+im*(1-a)
    return Image.fromarray(np.uint8(np.clip(im,0,1)*255+.5)),layers
def locate():
    input=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp")
    ids=("35a91eae-f19b-4da7-850f-b4153438b24c","bf98b540-96d3-4dbf-ac63-8d6d229c870a")
    ds=(530,115,1130,620)
    def high(x):
        b=x.astype(np.float32)
        return b-cv2.GaussianBlur(b,(0,0),3)
    raw_im={f:cx for f in range(1,13) if (cx:=high(np.array(Image.open(out.parent/f"v023/renders/frame_{f:02d}.png").convert("L").crop(ds)))) is not None}
    results=[]
    for i,guid in enumerate(ids):
        a=np.array(Image.open(input/("codex-clipboard-"+guid+".png")).convert("RGB"))
        red=(a[...,0]>=240)&(a[...,1]>=47)&(a[...,1]<=110)&(a[...,2]<=110)
        green=(a[...,0]<=52)&(a[...,1]>=150)&(a[...,2]<=115)
        mask=np.full(a.shape[:2],255,np.uint8)
        mask[165:343,125:294]=0
        def variant(scale):
            ww,hh=int(a.shape[1]*scale),int(a.shape[0]*scale)
            g=cv2.resize(high(cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)),(ww,hh))
            m=cv2.resize(mask,(ww,hh),interpolation=cv2.INTER_NEAREST)
            return g,m
        candidates=[]
        for scale in np.arange(.61,.785,.004):
            g,m=variant(scale)
            for f,x in raw_im.items():
                if g.shape[0]>x.shape[0] or g.shape[1]>x.shape[1]:continue
                v=cv2.matchTemplate(x,g,cv2.TM_CCORR_NORMED,mask=m)
                _,p,_,(dx,dy)=cv2.minMaxLoc(np.nan_to_num(v,posinf=0,neginf=0))
                candidates.append((p,f,float(scale),dx+ds[0],dy+ds[1]))
        sim,f,scale,x0,y0=max(candidates)
        def remap(mark):
            ys,xs=np.nonzero(mark & (mask==0))
            return np.stack([x0+np.rint(xs*scale),y0+np.rint(ys*scale)],axis=1).astype(int)
        red=remap(red)
        green=remap(green)
        results.append({"frame":f,"similarity":sim,"scale":scale,"translation":[x0,y0],"red":red.tolist(),"green":green.tolist()})
        print(i,sim,f,scale,x0,y0,"red",red.min(0),red.max(0),"green",green.min(0) if len(green) else None,green.max(0) if len(green) else None)
    (out/"annotations.json").write_text(json.dumps(results),"utf8")
    tile=Image.new("RGB",(2*(roi[2]-roi[0]),2*(roi[3]-roi[1])+28),(60,61,65))
    for i,anno in enumerate(results):
        f=anno["frame"]
        pic=Image.open(out.parent/f"v023/renders/frame_{f:02d}.png").convert("RGBA").crop(roi)
        xp=i*pic.width
        tile.paste(pic,(xp,0),pic)
        marked=pic.copy()
        d=ImageDraw.Draw(marked)
        for k,c in [('green','lime'),('red','red')]:
            for x,y in anno[k]:
                d.point((x-roi[0],y-roi[1]),fill=c)
        tile.paste(marked,(xp,pic.height+20),marked)
        ImageDraw.Draw(tile).text((xp+5,pic.height+3),str(f),fill="white")
    tile.resize((2*tile.width,2*tile.height)).save(out/"annotations_on_render.jpg",quality=95)
if __name__=="__main__":locate()

