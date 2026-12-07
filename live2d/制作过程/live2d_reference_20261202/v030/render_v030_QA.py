from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
out=Path(__file__).resolve().parent
root=out.parents[2]
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
before=out/"before"
after=out/"renders"
atlas=json.loads((out/"hair_fit_manifest.json").read_text("utf8"))["parts"]
p=np.asarray(Image.open(root/"live2d_reference_atlas_v030.png").convert("RGBA"))
src=np.asarray(Image.open(out/"source_packed.png").convert("RGBA"))
assert p.shape==src.shape==(1024,1024,4)
used=np.zeros((1024,1024),bool)
for k,d in atlas.items():
    x,y,u,v=d["tile"]
    used[y:v,x:u]=True
assert np.array_equal(src[~used],p[~used])
assert not np.any(np.array(Image.open(out/"occupied_uv.png"))[36:152,197:309])
def load(folder,f):
    return np.asarray(Image.open(folder/f"frame_{f:02d}.png").convert("RGBA"))
loc={}
for f in range(1,14):
    diff=np.any(load(before,f)!=load(after,f),axis=-1)
    y,x=np.where(diff)
    B=[int(x.min()),int(y.min()),int(x.max()),int(y.max())]
    assert 885<=B[0]<=B[2]<=1200 and 30<=B[1]<=B[3]<=280,(f,B)
    loc[f]=B
assert np.array_equal(load(after,1),load(after,13))
def hair_bounds(files):
    a=np.maximum.reduce([np.asarray(Image.open(f).convert("RGBA"))[...,3] for f in files])
    ys,xs=np.nonzero(a>=135)
    return [int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]
old=hair_bounds([before/f"hair_{name}_01.png" for name in ("back","front")])
new=hair_bounds([after/f"hair_{name}_01.png" for name in ("back","crown","fringe")])
report={"rendered_frame_count":len(list(after.glob("frame_*.png"))),"old_hair_bounds":old,"new_hair_bounds":new,
        "nonhair_atlas_bytes_identical":True,"new_tile_clear_of_old_footprints":True,"loop_pixel_identical":True,"rendered_change_bounds":loc}
(out/"render_v030_QA.json").write_text(json.dumps(report,indent=2),"utf8")
print(json.dumps(report))
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",19)
a=Image.open(root/"live2d_reference_atlas_v030.png").convert("RGBA")
bg=Image.new("RGBA",a.size,(62,66,71,255))
bg.alpha_composite(a)
draw=ImageDraw.Draw(bg)
names={"crown":"02 头顶原位","back":"04 后发原位","fringe":"03 刘海与耳侧"}
for k,b in atlas.items():
    x,y,u,v=b["tile"]
    draw.rectangle((x-2,y-2,u+2,v+2),outline="#70f1be",width=2)
    draw.text((x,max(2,y-28)),names[k],font=font,fill="#effbf5",stroke_fill="#161a1f",stroke_width=2)
bg.convert("RGB").save(out/"v030_atlas_positions.png",optimize=True)


