from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
base,new=[json.loads((o/f"qa_{n}.json").read_text("utf-8")) for n in ("042","043")]
assert base["shoot"]==new["shoot"] and base["tex"]==new["tex"]
keys=[k for k in base["curves"] if base["curves"][k]!=new["curves"][k]]
assert len(keys)==5 and all('["bust"]' in k for k in keys)
assert all(x["fixed"]==y["fixed"] for x,y in zip(base["checks"],new["checks"]))
cl=[]
for d in (base,new):
    arr=np.array([v["chest_points"] for v in d["checks"]])
    cl.append(float(np.ptp(arr[:,0:3,1].mean(axis=1))*100))
assert 1.75<cl[1]/cl[0]<2.8,cl
before=o.parent/"v042/实渲"
after=o/"实渲"
def load(folder,i):
    return Image.open(folder/f"frame_{i:03d}.png").convert("RGBA")
frames=[load(after,i) for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
box=[]
for f,im in enumerate(frames,1):
    d=np.max(np.abs(np.asarray(load(before,f),np.int16)-np.asarray(im,np.int16)),axis=2)
    yx=np.argwhere(d>2)
    if len(yx):
        y,x=yx.min(0)
        bb,rr=yx.max(0)
        assert 608<x<=rr<755 and 149<y<=bb<287,(f,x,y,rr,bb)
        box.append([f,int(x),int(y),int(rr),int(bb)])
report={"local_vertical_bust_range_px":cl,"changed_curves":keys,"frames":len(frames),
        "same_other_pose_samples":len(base["checks"]),"pixel_bounds":box,"same_loop_boundary":True}
(o/"V043_验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print("Measured local chest displacement:",cl)
def view(f,box,dims):
    fg=f.crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(57,61,68,255));bg.alpha_composite(fg)
    return bg.convert("RGB")
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
w,h=275,208
board=Image.new("RGB",(4*(w+10)+10,2*(h+36)+10),(25,29,34))
d=ImageDraw.Draw(board)
for row,(tag,folder) in enumerate((("V042",before),("V043",after))):
    for j,(f,l) in enumerate(((13,"随上身抬起"),(28,"身体伏低"),(32,"胸部后落"),(36,"回弹"))):
        x,y=10+j*(w+10),10+row*(h+36)
        board.paste(view(load(folder,f),(600,121,775,254),(w,h)),(x,y))
        d.text((x+3,y+h+6),f"{tag} · 第 {f:02} 帧  {l}",font=font,fill=(233,237,241))
board.save(o/"V043_胸部动作对照.png",optimize=True)
clip=[view(im,(422,26,868,318),(624,410)) for im in frames[:-1]]
dur=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(37)]
clip[0].save(o/"V043_待机胸部余摆.webp",save_all=True,append_images=clip[1:],duration=dur,loop=0,method=5,quality=92)
