from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
f=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-4bbc172b-7b4e-472c-993f-5442fae45d50.jpg")
im=Image.open(f).convert("RGB")
box=(675,190,945,353)
s=4
p=im.crop(box).resize(((box[2]-box[0])*s,(box[3]-box[1])*s),Image.Resampling.LANCZOS)
d=ImageDraw.Draw(p,"RGBA")
for x in range(680,945,10):
    px=(x-box[0])*s
    d.line((px,0,px,p.height),fill=(62,141,176,105))
    d.text((px+2,2),str(x),fill="white",stroke_width=2,stroke_fill="#31405b")
for y in range(200,353,10):
    py=(y-box[1])*s
    d.line((0,py,p.width,py),fill=(62,141,176,105))
    d.text((1,py),str(y),fill="white",stroke_width=2,stroke_fill="#31405b")
p.save(root/"attachment_hip_grid.png")
print(im.size)
