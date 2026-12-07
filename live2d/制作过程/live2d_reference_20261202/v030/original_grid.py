from PIL import Image,ImageDraw
import json
from pathlib import Path
o=Path(__file__).resolve().parent
x0,y0,x1,y1=918,66,1176,248
s=3
c=Image.new("RGB",((x1-x0)*s*2,(y1-y0)*s*2),(61,63,68))
draw=ImageDraw.Draw(c)
for n,name in enumerate(("frame_01","hair_front_01","hair_back_01","face_01")):
    a=Image.open(o/"before"/(name+".png")).convert("RGBA").crop((x0,y0,x1,y1))
    bg=Image.new("RGBA",a.size,(61,63,68,255));bg.alpha_composite(a)
    bg=bg.resize((a.width*s,a.height*s),Image.Resampling.NEAREST)
    X,Y=n%2*a.width*s,n//2*a.height*s
    c.paste(bg.convert("RGB"),(X,Y))
    for x in range(920,1177,10):
        for y in range(70,249,10):
            q=(X+(x-x0)*s,Y+(y-y0)*s)
            draw.point(q,fill="#8bf09d")
        draw.text((X+(x-x0)*s,Y+1),str(x),fill="#a8fbbb")
    for y in range(70,249,10):
        draw.text((X+2,Y+(y-y0)*s),str(y),fill="#a8fbbb")
c.save(o/"original_grid.jpg",quality=95)

