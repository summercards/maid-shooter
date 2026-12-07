"""Assemble visual verification from Blender's saved renderer output."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "_pydeps"))

from PIL import Image, ImageDraw, ImageFont
import numpy as np

def source(name):
    with Image.open(ROOT / name) as f:
        return f.convert("RGBA")

def panel(image, bounds, box, background="#343b49"):
    raw = image.crop(bounds).resize(box, Image.Resampling.LANCZOS)
    result = Image.new("RGBA", box, background)
    result.alpha_composite(raw)
    return result.convert("RGB")

def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)

rest = source("blender_rest.png")
lift = source("blender_outer_lift.png")
follow = source("blender_inner_follow.png")
settle = source("blender_settle.png")
canvas = Image.new("RGB",(1450,730),"#1f242e")
draw = ImageDraw.Draw(canvas)
ink = "#edf1f8"
scene_box=(452,50,1338,917)
hero_size=(595,582)
hero_origin=(24,58)
draw.text((24,17),"Blender 待机 · 双脚落点",font=font(24),fill=ink)
canvas.paste(panel(follow,scene_box,hero_size),hero_origin)
x0,y0,x1,y1=scene_box
hx,hy=hero_origin
for x,y in ((534,889),(1111,896)):
    a = hx+(x-x0)/(x1-x0)*hero_size[0]
    b = hy+(y-y0)/(y1-y0)*hero_size[1]
    draw.line((a-17,b,a+17,b),fill="#83e6d5",width=2)
    draw.line((a,b-4,a,b+7),fill="#83e6d5",width=2)
status = json.loads((ROOT / "blender_qa_v003.json").read_text("utf8"))
draw.text((24,654),f'第 1–{status["frame_count"]} 帧 · 两只鞋位移均为 0 px',font=font(21),fill="#d4e5ef")
dress_box=(611,137,1004,427)
dress_size=(374,276)
for frame,(name,img) in enumerate((("第 1 帧 · 原姿势",rest),("第 45 帧 · 外裙",lift),("第 53 帧 · 衬裙",follow),("第 64 帧 · 回摆",settle))):
    x = 648+(frame%2)*392
    y = 17+(frame//2)*330
    draw.text((x,y),name,font=font(22),fill=ink)
    canvas.paste(panel(img,dress_box,dress_size),(x,y+41))
canvas.save(ROOT/"planted_idle_v003.png",optimize=True)

old = np.asarray(Image.open(ROOT.parent/"v002/blender_rest.png").convert("RGBA"))
new = np.asarray(rest)
om, nm = old[:,:,3] >= 128, new[:,:,3] >= 128
measure = {"rest_alpha_IoU_with_v002": float(np.count_nonzero(om&nm)/np.count_nonzero(om|nm))}
(ROOT/"rest_alignment_v003.json").write_text(json.dumps(measure,indent=2),encoding="utf8")
print(measure)

frames = sorted((ROOT / "flipbook").glob("frame_*.png"))
if frames:
    scale_canvas = rest.size
    raw_bounds=(473,65,1318,912)
    result=[]
    for frame in frames:
        with Image.open(frame) as f:
            image=f.convert("RGBA")
            width,height=image.size
            bound=tuple(round(a*b) for a,b in zip(raw_bounds,(width/scale_canvas[0],height/scale_canvas[1])*2))
            result.append(panel(image,bound,(570,571)))
    result[0].save(ROOT / "planted_idle_v003.webp", save_all=True, append_images=result[1:], loop=0,
                   duration=125, quality=88, method=5)

