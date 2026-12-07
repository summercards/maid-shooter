from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
a,b=[json.loads((o/f"verify_{v}.json").read_text("utf-8")) for v in ("034","035")]
assert a==b
focus=[]
for f in range(1,14):
    v0=np.asarray(Image.open(o/f"base_{f:02d}.png").convert("RGBA"),np.int16)
    v1=np.asarray(Image.open(o/f"new_{f:02d}.png").convert("RGBA"),np.int16)
    pixels=np.argwhere(np.max(abs(v1-v0),axis=2)>1)
    y,x=pixels.min(0)
    b,r=pixels.max(0)
    assert 872<x<=r<970 and 161<y<=b<250 and r-x<35 and b-y<30,(f,x,y,r,b)
    focus.append([int(i) for i in (x,y,r,b,len(pixels))])
print("frames changed only by the shoulder correction",focus)
assert (o/"new_01.png").is_file() and (o/"new_13.png").is_file()
assert Image.open(o/"new_01.png").tobytes()==Image.open(o/"new_13.png").tobytes()
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
def finish(frame,box,area):
    q=frame.crop(box).resize(area,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",q.size,(61,64,68,255));bg.alpha_composite(q)
    return bg.convert("RGB")
bg=Image.new("RGB",(1030,462),(31,34,39))
d=ImageDraw.Draw(bg)
r=(876,158,1000,260)
for i,(v,tag) in enumerate((("V034","base"),("V035","new"))):
    panel=finish(Image.open(o/f"{tag}_06.png").convert("RGBA"),r,(496,408))
    x=10+510*i
    bg.paste(panel,(x,10))
    d.text((x+8,424),f"{v} · 第 6 帧肩背实渲",font=font,fill=(232,235,237))
bg.save(o/"V035_肩背修整前后.png",optimize=True)
sizes=(252,180)
proof=Image.new("RGB",(4*(sizes[0]+12)+12,4*(sizes[1]+36)+12),(31,34,39))
d=ImageDraw.Draw(proof)
for n,(x,y,r,b,amount) in enumerate(focus):
    x,y=round((x+r)/2),round((y+b)/2)
    src=Image.open(o/f"new_{n+1:02d}.png").convert("RGBA")
    panel=finish(src,(x-31,y-21,x+53,y+39),sizes)
    dx,dy=12+n%4*(sizes[0]+12),12+n//4*(sizes[1]+36)
    proof.paste(panel,(dx,dy))
    d.text((dx+3,dy+sizes[1]+4),f"第 {n+1:02d} 帧",font=font,fill=(232,235,237))
proof.save(o/"V035_逐帧验收.png",optimize=True)
