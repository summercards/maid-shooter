from pathlib import Path
from PIL import Image,ImageDraw
import shutil,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
p=Path(r"C:/Users/zhuangmenghong/Downloads/银发红眸少女侧颜与酒红蝴蝶结 (1).png")
f=o/"新头部原画.png"
if not f.exists():shutil.copy2(p,f)
a=Image.open(f).convert("RGBA")
alpha=np.array(a)[...,3]
print("alpha quantiles:",np.percentile(alpha,[0,5,10,20,30,40,50,60,70,80,90,95,100]),"full alpha pixels",int((alpha>=250).sum()))
for k in (1,40,90,150,220,250):
    ys,xs=np.where(alpha>=k)
    print(k,len(ys),(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())) if len(ys) else None)
grid=Image.new("RGB",(1260,500),(58,61,68))
for i,k in enumerate((None,180,242)):
    c=a.copy()
    if k:c.putalpha(Image.fromarray(np.where(alpha>=k,255,0).astype(np.uint8)))
    bg=Image.new("RGBA",a.size,(58,61,68,255));bg.alpha_composite(c)
    q=bg.convert("RGB").resize((420,280),Image.Resampling.LANCZOS)
    grid.paste(q,(i*420,0))
    d=ImageDraw.Draw(grid);d.text((i*420+5,281),f"alpha {k}",fill="white")
b=a.getchannel("A").resize((420,200))
grid.paste(b,(0,300))
grid.save(o/"head_alpha_diagnostic.jpg",quality=96)

