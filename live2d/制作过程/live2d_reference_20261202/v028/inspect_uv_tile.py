from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
root=out.parents[2]
atlas=np.array(Image.open(root/"live2d_reference_atlas_v023.png").convert("RGBA"))
roi=(507,427,712,565)
a=Image.fromarray(atlas[roi[1]:roi[3],roi[0]:roi[2]])
z=4
bg=Image.new("RGBA",a.size,(49,51,56,255));bg.alpha_composite(a)
m=bg.resize((a.width*z,a.height*z),Image.Resampling.NEAREST)
d=ImageDraw.Draw(m)
for x in range(510,711,10):
    for y in range(430,564,10):
        d.point(((x-roi[0])*z,(y-roi[1])*z),fill="#f5a212")
    d.text(((x-roi[0])*z,0),str(x),fill="#e9e9eb")
for y in range(430,565,10):
    d.text((1,(y-roi[1])*z),str(y),fill="#ffffff")
old_uv=json.loads((out.parent/"v027/blend_projection_v027.json").read_text())["uv"]
for i,(x,y) in enumerate(old_uv):
    xx,yy=(x-roi[0])*z,(y-roi[1])*z
    d.ellipse((xx-2,yy-2,xx+2,yy+2),fill="#40ee95")
    d.text((xx+3,yy),str(i),fill="#40ee95")
m.convert("RGB").save(out/"back_tile_uv_map.png",optimize=True)
for x in range(511,600,3):
    v=np.flatnonzero(atlas[433:561,x,3]>110)+433
    if len(v):
        print(x,int(v.min()),int(v.max()))

