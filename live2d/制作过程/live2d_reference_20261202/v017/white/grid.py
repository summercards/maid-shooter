from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from scipy import ndimage as nd
import numpy as np
import sys
out=Path(__file__).parent
source=Image.open(sys.argv[1]).convert("RGBA")
color=np.asarray(source)
y,x=np.where(color[:,:,3]>=245)
print("245 range",min(x),min(y),max(x),max(y))
for t in [70,120,165,205,230,240,245,248,250,252]:
    mask=color[:,:,3]>=t
    lab,n=nd.label(mask)
    counts=np.bincount(lab.ravel()); counts[0]=0
    body=lab==counts.argmax()
    yy,xx=np.where(body)
    rgb=color[mask & ~body,:3]
    print(t,len(xx),len(rgb),min(xx),min(yy),max(xx),max(yy),nd.binary_fill_holes(body).sum()-len(xx))
bg=Image.new("RGBA",source.size,(63,71,84,255))
bg.alpha_composite(source)
f=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",14)
d=ImageDraw.Draw(bg)
for x in range(0,source.width,50):
    d.line([x,80,x,1086],fill=(54,102,109,170),width=1)
    for y in (375,775):
        d.text((x+2,y),str(x),font=f,fill="yellow",stroke_width=1)
for y in range(100,source.height,25):
    d.line([0,y,source.width,y],fill=(80,94,101,130),width=1)
    for x in (4,450,950,1410):
        d.text((x,y+2),str(y),font=f,fill="yellow",stroke_width=1)
bg.convert("RGB").save(out/"grid_full.png")
for name,rect in [("left",(15,410,535,865)),("middle",(470,405,1040,700)),("right",(950,535,1420,1000))]:
    bg.crop(rect).convert("RGB").save(out/f"grid_{name}.png")

