from pathlib import Path
import sys, json
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"_pydeps"))
import numpy as np, cv2
from PIL import Image
out=Path(__file__).resolve().parent
render=out.parent/"v022/renders_v022"
temp=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp")
inps=["61179c10-6a56-422f-9e23-f74f0ae65775","9d138db0-bd4b-4625-aba7-013c486f25e2"]
mask_regions=[(118,88,163,144),(140,143,182,208),(280,222,382,281)]
ims={f:np.array(Image.open(render/("frame_%02d.png"%f)).convert("L").crop((530,100,1080,510))) for f in range(1,13)}
for j,guid in enumerate(inps):
    rgb=np.array(Image.open(temp/("codex-clipboard-"+guid+".png")).convert("RGB"))
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    hh,ww=gray.shape
    mask=np.ones((hh,ww),np.uint8)*255
    for x,y,u,v in (mask_regions[:1] if j==0 else mask_regions[1:]):
        mask[y:v,x:u]=0
    good=[]
    for factor in np.arange(.55,1.0,.01):
        shape=(int(ww*factor),int(hh*factor))
        template=cv2.resize(gray,shape)
        tm=cv2.resize(mask,shape,interpolation=cv2.INTER_NEAREST)
        ts=template-cv2.GaussianBlur(template.astype(np.float32),(0,0),4)
        for f,x in ims.items():
            xs=x-cv2.GaussianBlur(x.astype(np.float32),(0,0),4)
            if template.shape[1]>xs.shape[1]:continue
            corr=cv2.matchTemplate(xs,ts,cv2.TM_CCORR_NORMED,mask=tm)
            _,v,_,xy=cv2.minMaxLoc(np.nan_to_num(corr,posinf=0,neginf=0))
            good.append((v,f,factor,xy[0]+530,xy[1]+100))
    results=sorted(good,reverse=True)[:5]
    print(j,rgb.shape,results)
    _,f,scale,dx,dy=results[0]
    print([(int(dx+x*scale),int(dy+y*scale),int(dx+u*scale),int(dy+v*scale)) for x,y,u,v in (mask_regions[:1] if j==0 else mask_regions[1:])])
base=json.loads((out/"base_projection.json").read_text("utf8"))
for k in ['skirt_lace_back','skirt_lace','leg_left','leg_right','pelvis']:
    q=base["meshes"][k]
    a=np.array(q["xy"])
    b=np.array(q["uv"])
    for pos in [a,b]:
        print(k,np.round(pos.min(0),3),np.round(pos.max(0),3))
    for mat in q["mat"]:
        print(mat)

