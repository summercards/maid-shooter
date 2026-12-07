from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
p=Path(__file__).parent
m=json.loads((p/'layers/layers.json').read_text(encoding='utf-8'))
all_items=[r for r in m["layers"] if r["id"].startswith("skirt") or r["id"] in {"leg_left","leg_right","pelvis","torso"}]
dest=Image.new("RGBA",(1280,210*((len(all_items)+3)//4)),(43,49,58,255))
draw=ImageDraw.Draw(dest)
for n,row in enumerate(all_items):
 x,y=(n%4)*320,(n//4)*210
 for i in range(12):
  for j in range(7):
   if (i+j)%2==0:
    draw.rectangle((x+14+i*24,y+13+j*24,x+14+(i+1)*24,y+13+(j+1)*24),fill=(49,64,79,255))
 im=Image.open(p/'layers'/row["file"]).convert('RGBA')
 q=min(1.15,280/im.width,157/im.height)
 im=im.resize((round(im.width*q),round(im.height*q)),Image.Resampling.LANCZOS)
 dest.alpha_composite(im,dest=(x+(320-im.width)//2,y+18+(157-im.height)//2))
 draw.text((x+21,y+183),row['id'],fill='white',font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',19))
dest.save(p/'_raster_cards.png')


