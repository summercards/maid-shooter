from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
a=json.loads((o.parent/"v037/qa_37.json").read_text("utf-8"))
b=json.loads((o/"qa_37.json").read_text("utf-8"))
assert a["shoot_digest"]==b["shoot_digest"]
assert not b["flips"] and b["shoe_delta_px"]==0 and b["loop_delta_px"]==0
folders=(o.parent/"v037/实渲",o/"实渲")
def read(d,i):
    return Image.open(d/f"frame_{i:03d}.png").convert("RGBA")
frames=[read(folders[1],i) for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
foot_start=int(843*.66)
foot=np.asarray(frames[0],np.int16)[foot_start:]
assert all(np.array_equal(foot,np.asarray(f,np.int16)[foot_start:]) for f in frames)
def view(frame,crop,dims):
    im=frame.crop(crop).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(57,61,68,255))
    bg.alpha_composite(im)
    return bg.convert("RGB")
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
phase=(1,11,28,38)
crop=(319,103,777,601)
w,h=296,322
grid=Image.new("RGB",((w+12)*4+12,(h+36)*2+12),(28,31,37))
d=ImageDraw.Draw(grid)
for row,(version,folder) in enumerate(zip(("V037","V038"),folders)):
    for j,i in enumerate(phase):
        x,y=12+j*(w+12),12+row*(h+36)
        grid.paste(view(read(folder,i),crop,(w,h)),(x,y))
        state={1:"抬升",11:"高点",28:"下沉",38:"闭合"}[i]
        d.text((x+2,y+h+5),f"{version} · 第 {i:02} 帧  {state}",font=font,fill=(233,236,240))
grid.save(o/"V038_双腿屈膝对照.png",optimize=True)
crop=(314,14,874,601)
clip=[view(z,crop,(545,571)) for z in frames[:-1]]
dur=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(37)]
clip[0].save(o/"V038_待机屈膝循环.webp",save_all=True,append_images=clip[1:],duration=dur,loop=0,quality=92,method=5)

# Contact sheet for inspecting the knees, cuff overlap and plantar anchors.
crop=(301,95,790,598)
w,h=235,241
full=Image.new("RGB",((w+8)*6+8,(h+29)*7+8),(28,31,37))
d=ImageDraw.Draw(full)
for j,frame in enumerate(frames):
    x,y=8+j%6*(w+8),8+j//6*(h+29)
    full.paste(view(frame,crop,(w,h)),(x,y))
    d.text((x+4,y+h+3),f"{j+1:02} 帧",font=font,fill=(232,236,241))
full.save(o/"V038_腿部逐帧验收.png",optimize=True)
print("rendered poses",len(frames),"sole pixels fixed, loop identical, firing scene exact")
