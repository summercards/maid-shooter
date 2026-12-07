from pathlib import Path
from PIL import Image,ImageDraw
import sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np,cv2
X,Y,E,F=927,151,1089,222
z=5
can=Image.new("RGB",((E-X)*z*2,(F-Y)*z*2),(61,64,70))
d=ImageDraw.Draw(can)
for i,(path,title) in enumerate([("before/frame_01.png","old"),("renders/frame_01.png","new"),("before/hair_back_01.png","old back"),("renders/hair_back_01.png","new back")]):
    im=Image.open(o/path).convert("RGBA").crop((X,Y,E,F))
    b=Image.new("RGBA",im.size,(62,64,70,255));b.alpha_composite(im)
    x0,y0=(i%2)*(E-X)*z,(i//2)*(F-Y)*z
    can.paste(b.resize(((E-X)*z,(F-Y)*z),Image.Resampling.NEAREST).convert("RGB"),(x0,y0))
    for x in range(930,E,10):
        for y in range(160,F,10):
            d.point((x0+(x-X)*z,y0+(y-Y)*z),fill="#73ea88")
        d.text((x0+(x-X)*z,y0+2),str(x),fill="white")
    for y in range(160,F,10): d.text((x0+2,y0+(y-Y)*z),str(y),fill="white")
    d.text((x0+6,y0+328),title,fill="white")
can.save(o/"nape_position_check.jpg",quality=94)

