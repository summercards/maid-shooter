from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
a,b=[json.loads((o/f"qa_{n}.json").read_text("utf-8")) for n in ("037","040")]
for key in ("fixed","meshes","shoot_curves","allowed"):
    assert a[key]==b[key],key
edited={k for k in a["curves"] if a["curves"][k]!=b["curves"][k]}
assert edited and edited.issubset(set(a["allowed"]))
largest=0.
bounds={}
for i,(row,other) in enumerate(zip(a["poses"].values(),b["poses"].values())):
    phase=1+i/4
    d=np.concatenate([np.asarray(other[k])-np.asarray(row[k]) for k in row])
    change=float(np.linalg.norm(d,axis=1).max()*100)
    if phase<=22 or phase>=34:
        assert change<.00001,(phase,change)
    largest=max(largest,change)
assert 4<largest<11,largest
before=o.parent/"v037/实渲"
after=o/"实渲"
def load(folder,f):
    return Image.open(folder/f"frame_{f:03d}.png").convert("RGBA")
frames=[load(after,i) for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
for f,new in enumerate(frames,1):
    old=load(before,f)
    d=np.max(np.abs(np.asarray(old,np.int16)-np.asarray(new,np.int16)),axis=2)
    if f<=22 or f>=34:
        assert d.max()==0,(f,d.max())
        continue
    yx=np.argwhere(d>2)
    if len(yx):
        y,x=yx.min(0)
        yy,xx=yx.max(0)
        assert 375<x<xx<666 and 104<y<yy<310,(f,x,y,xx,yy)
        bounds[f]=[int(x),int(y),int(xx),int(yy)]
def view(frame,box,dims):
    image=frame.crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(58,63,69,255))
    bg.alpha_composite(image)
    return bg.convert("RGB")
note={"peak_extra_skirt_movement_px":largest,"changed_curves":len(edited),
      "same_non_skirt_poses":149,"loop_pixel_equal":True,"pixel_changes":bounds}
(o/"V040_验收.json").write_text(json.dumps(note,indent=2),"utf-8")
print(json.dumps(note,ensure_ascii=False))
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
w,h=329,208
sheet=Image.new("RGB",(3*(w+10)+10,2*(h+35)+10),(25,29,34))
d=ImageDraw.Draw(sheet)
for row,(v,folder) in enumerate((("V037",before),("V040",after))):
    for idx,f in enumerate((25,28,32)):
        x,y=10+idx*(w+10),10+row*(h+35)
        sheet.paste(view(load(folder,f),(385,101,730,321),(w,h)),(x,y))
        d.text((x+3,y+h+6),f"{v} · 第 {f:02d} 帧",font=font,fill="white")
sheet.save(o/"V040_裙摆对照.png",optimize=True)
clip=[view(f,(313,13,871,602),(544,574)) for f in frames[:-1]]
time=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(37)]
clip[0].save(o/"V040_待机循环.webp",save_all=True,append_images=clip[1:],duration=time,
             loop=0,quality=92,method=5)
