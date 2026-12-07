from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
root=Path(__file__).parent
im=Image.open(sys.argv[1])
for name,box in {'nape':(924,167,1101,236),'legs':(485,240,1180,913),'head':(917,65,1305,365),'skirt':(610,133,1015,439)}.items():
 x0,y0,x1,y1=box
 zoom=2 if name in ('head','skirt','nape') else 1
 out=im.crop(box).resize(((x1-x0)*zoom,(y1-y0)*zoom))
 dr=ImageDraw.Draw(out,'RGBA')
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',10 if zoom==1 else 13)
 for x in range((x0//20+1)*20,x1,20):
  dx=(x-x0)*zoom
  dr.line((dx,0,dx,out.height),fill=(20,180,255,85))
  for dy in range(0,out.height,(100 if zoom==1 else 130)):
   dr.text((dx+1,dy+1),str(x),fill='white',stroke_width=1,stroke_fill='black',font=font)
 for y in range((y0//20+1)*20,y1,20):
  dy=(y-y0)*zoom
  dr.line((0,dy,out.width,dy),fill=(20,180,255,85))
  for dx in range(0,out.width,(100 if zoom==1 else 130)):
   dr.text((dx+1,dy+1),str(y),fill='white',stroke_width=1,stroke_fill='black',font=font)
 out.save(root/f'_grid_{name}.png')

