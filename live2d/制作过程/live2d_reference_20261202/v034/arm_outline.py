from pathlib import Path
import runpy
from PIL import Image, ImageDraw

o=Path(__file__).resolve().parent
import sys
sys.path.insert(0,str(o.parent/'_pydeps'))
import numpy as np
p=runpy.run_path(str(o/"prepare_v034.py"))
box=p["spec"]["arm_near"]
grid=p["coord_grid"](box,3)
raw=p["old_plate"]("arm_near",grid)
old=p["as_image"](raw)
out=Image.new("RGBA",old.size,(57,61,69,255));out.alpha_composite(old)
d=ImageDraw.Draw(out,"RGBA")
for x in range(1000,1200,5):
    pos=(x-box[0])*3
    d.line((pos,0,pos,out.height),fill=(162,240,171,80));d.text((pos+1,2),str(x),fill="white")
for y in range(205,367,5):
    pos=(y-box[1])*3
    d.line((0,pos,out.width,pos),fill=(162,240,171,80));d.text((2,pos+1),str(y),fill="white")
trace=(p["curve"](p["arm_edge"])-np.asarray(box[:2]))*3
d.line([tuple(v) for v in trace],fill=(75,75,255,230),width=2)
out.save(o/"手臂描边检查.png")
