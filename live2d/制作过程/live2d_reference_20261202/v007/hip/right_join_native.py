from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import numpy as np, json
p=Path(__file__).parent
work=p.parent.parent
manifest=json.loads((p/'layers/layers.json').read_text(encoding='utf8'))
views=[work/'reference_chroma_key.png',p/'layers_composite.png']
boxes=[(794,261,955,380)]
board=Image.new('RGBA',(984,500),(35,49,62,255)); d=ImageDraw.Draw(board,'RGBA')
f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
for i,q in enumerate(views):
 img=Image.open(q).convert('RGBA')
 for box in boxes:
  l,t,r,b=box; zoom=3
  x0=i*492+3; y0=28
  view=img.crop(box).resize(((r-l)*zoom,(b-t)*zoom))
  board.alpha_composite(view,(x0,y0))
  d.text((x0,y0-24),['Original still','V007 rest'][i],fill='white',font=f)
  for x in range((l//10+1)*10,r,10):
   xx=x0+(x-l)*zoom
   d.line((xx,y0,xx,y0+view.height),fill=(70,128,192,96))
   d.text((xx,y0-14),str(x),fill='white',font=f)
  for y in range((t//10+1)*10,b,10):
   yy=y0+(y-t)*zoom
   d.line((x0,yy,x0+view.width,yy),fill=(70,128,192,96))
   d.text((x0,yy),str(y),fill='white',font=f)
board.save(p/'right_join_native.png')
for x,y in [(836,292),(850,302),(862,313),(876,316),(892,334),(900,335),(912,341),(927,362),(930,359),(933,354)]:
 a=[]
 for row in manifest['layers']:
  l,t,r,b=row['bbox']
  if l<=x<r and t<=y<b:
   val=Image.open(p/'layers'/row['file']).convert('RGBA').getpixel((x-l,y-t))
   if val[3]>0:
    a.append((row['id'],val))
 print(x,y,Image.open(views[0]).getpixel((x,y)),Image.open(views[1]).getpixel((x,y)),a)

