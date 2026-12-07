from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
a,b=[json.loads((o/f"qa_{n}.json").read_text("utf-8")) for n in ("040","041")]
for k in ("fixed","meshes","shoot_curves","allowed"):
    assert a[k]==b[k],k
edits={k for k in a["curves"] if a["curves"][k]!=b["curves"][k]}
assert edits and edits.issubset(set(a["allowed"]))
assert b["min_area_ratio"]>0
phase=b["phase"]
shoulder=max(phase,key=lambda k:phase[k]["shoulder"])
assert int(shoulder)==108
ranges={}
for n in ("red_near","lace_near"):
    height=[phase[str(i)][n] for i in range(4*29,4*33+1)]
    top=min(float(v[n]) for v in phase.values())
    ranges[n]=max(height)-top
    assert ranges[n]<2.3
    assert phase["144"][n]>top+10
before=o.parent/"v040/实渲"
after=o/"实渲"
def load(folder,i):
    return Image.open(folder/f"frame_{i:03d}.png").convert("RGBA")
frames=[load(after,i) for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
changed=[]
for f,im in enumerate(frames,1):
    d=np.max(np.abs(np.asarray(load(before,f),np.int16)-np.asarray(im,np.int16)),axis=2)
    if f<=22 or f==38:
        assert d.max()==0,(f,d.max())
    yx=np.argwhere(d>1)
    if len(yx):
        y,x=yx.min(0);bottom,right=yx.max(0)
        assert 375<x<=right<666 and 104<y<=bottom<310,(f,x,y,right,bottom)
        changed.append(f)
report={"frames_changed":changed,"shoulder_low_frame":1+int(shoulder)/4,
        "hem_from_peak_during_frames_30_to_34_px":ranges,"non_skirt_pose_samples":149,
        "loop_render_pixel_equal":True,"changed_curves":len(edits)}
(o/"V041_验收.json").write_text(json.dumps(report,indent=2),"utf-8")
print(json.dumps(report))
def view(f,box,dims):
    fg=f.crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(57,61,68,255))
    bg.alpha_composite(fg)
    return bg.convert("RGB")
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
w,h=285,182
board=Image.new("RGB",(4*(w+10)+10,2*(h+36)+10),(25,29,34))
d=ImageDraw.Draw(board)
for row,(tag,folder) in enumerate((("V040",before),("V041",after))):
    for j,(f,l) in enumerate(((28,"身体伏低"),(31,"摆到高位"),(34,"高位余摆"),(37,"回落"))):
        x,y=10+j*(w+10),10+row*(h+36)
        board.paste(view(load(folder,f),(385,102,725,319),(w,h)),(x,y))
        d.text((x+3,y+h+6),f"{tag} · 第 {f:02d} 帧  {l}",font=font,fill=(233,237,241))
board.save(o/"V041_裙摆高位时序对照.png",optimize=True)
clip=[view(f,(313,13,871,602),(544,574)) for f in frames[:-1]]
delay=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(37)]
clip[0].save(o/"V041_裙摆余摆循环.webp",save_all=True,append_images=clip[1:],
             duration=delay,loop=0,method=5,quality=92)
