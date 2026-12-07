from pathlib import Path
from PIL import Image,ImageDraw
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
d=json.loads((o/"V033_组件投影.json").read_text("utf-8"))
for k,v in d["objects"].items():
    px=np.array([p["screen"] for p in v["vertices"]])
    weights=sorted({b for p in v["vertices"] for b in p["weights"]})
    olduv=np.array([[(u*1024,(1-v)*1024) for u,v in s] for p,s in v["faces"]]).reshape(-1,2)
    world=np.array([px[i][:2] for ids,_ in v["faces"] for i in ids])
    A=np.c_[world,np.ones(len(world))]
    M=np.linalg.lstsq(A,olduv,rcond=None)[0]
    res=abs(A@M-olduv).max()
    img=Image.open(o/"原始单层"/f"{k}.png")
    print(k,len(px),np.round([px.min(0),px.max(0)],2),weights, "uv_affine_error",res,"alpha_box",img.getbbox(), "UV tile",olduv.min(0),olduv.max(0))
    if k not in ("arm_near","arm_far","gun","skirt_bow"):continue
    x,y,r,b=img.getbbox();x-=8;y-=8;r+=8;b+=8
    enlarged=img.crop((x,y,r,b)).resize(((r-x)*3,(b-y)*3),Image.Resampling.BICUBIC)
    bg=Image.new("RGBA",enlarged.size,(93,98,104,255));bg.alpha_composite(enlarged)
    dr=ImageDraw.Draw(bg,"RGBA")
    for ix in range(((x+9)//10)*10,r,10):
        xx=3*(ix-x);dr.line((xx,0,xx,bg.height),fill=(142,244,181,80));dr.text((xx+1,1),str(ix),fill="white")
    for iy in range(((y+9)//10)*10,b,10):
        yy=3*(iy-y);dr.line((0,yy,bg.width,yy),fill=(142,244,181,80));dr.text((1,yy+1),str(iy),fill="white")
    bg.convert("RGB").save(o/f"{k}_轮廓网格.jpg",quality=96)
for k,v in d["bones"].items():
    if k in ("gun","pelvis","skirt_yoke","skirt_bow","arm_upper_near","arm_fore_near"):
        print(k,v["parent"],[round(c,1) for c in v["head"][:2]], [round(c,1) for c in v["tail"][:2]],v["curves"])
