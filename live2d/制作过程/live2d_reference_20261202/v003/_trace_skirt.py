from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
p=Path(__file__).parent
im=Image.open(sys.argv[1])
for name,box in {"west":(620,205,770,390),"central":(723,207,900,346),"east":(823,240,977,431),"root":(710,140,975,263)}.items():
 x,y,x1,y1=box
 z=4
 out=im.crop(box).resize(((x1-x)*z,(y1-y)*z))
 d=ImageDraw.Draw(out,'RGBA')
 f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',11)
 for sx in range(((x+9)//10)*10,x1,10):
  xt=(sx-x)*z
  d.line((xt,0,xt,out.height),fill=(120,205,255,82),width=1)
  for sy in [0,out.height//2,out.height-15]:
   d.text((xt+1,sy),str(sx),font=f,fill='white',stroke_width=1,stroke_fill='black')
 for sy in range(((y+9)//10)*10,y1,10):
  yt=(sy-y)*z
  d.line((0,yt,out.width,yt),fill=(120,205,255,82),width=1)
  for sx in [0,out.width//2]:
   d.text((sx+1,yt+1),str(sy),font=f,fill='white',stroke_width=1,stroke_fill='black')
 out.save(p/("_trace_"+name+".png"))

