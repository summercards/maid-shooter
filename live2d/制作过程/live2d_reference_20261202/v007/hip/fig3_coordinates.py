from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
p=Path(__file__).parent
image=Image.open(sys.argv[1]).convert('RGBA')
for tag,bb in {'fig3':(274,143,647,385)}.items():
 x,y,r,b=bb
 q=image.crop(bb).resize(((r-x)*3,(b-y)*3))
 dr=ImageDraw.Draw(q,'RGBA')
 font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
 for xs in range((x//10+1)*10,r,10):
  bx=(xs-x)*3
  dr.line((bx,0,bx,q.height),fill=(75,171,254,98))
  for row in [0,q.height//2,q.height-18]:
   dr.text((bx+1,row+1),str(xs),font=font,fill='white',stroke_width=1,stroke_fill='black')
 for ys in range((y//10+1)*10,b,10):
  by=(ys-y)*3
  dr.line((0,by,q.width,by),fill=(75,171,254,98))
  for col in [0,q.width//2]:
   dr.text((col+1,by+1),str(ys),font=font,fill='white',stroke_width=1,stroke_fill='black')
 q.save(p/(tag+'_coordinates.png'))

