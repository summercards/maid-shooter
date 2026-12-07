from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json
root=Path(__file__).resolve().parent
rows={r["id"]:r for r in json.loads((root/'source/layers.json').read_text('utf8'))['layers']}
r=rows['leg_right']; print(r['bbox'])
L,T,_,_=r['bbox']
out=Image.new('RGB',(1100,570),'#1f2630')
d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
x0,y0,x1,y1=773,230,960,393
for k,p in enumerate([root.parent/'v013/source'/json.loads((root.parent/'v013/source/layers.json').read_text('utf8'))['layers'][next(i for i,r in enumerate(json.loads((root.parent/'v013/source/layers.json').read_text('utf8'))['layers']) if r['id']=='leg_right')]['file'],root/'source/leg_right_v014_base.png']):
 im=Image.open(p).convert('RGBA').crop((x0-L,y0-T,x1-L,y1-T)).resize(((x1-x0)*2,(y1-y0)*2))
 a,b=25+k*420,42
 out.paste(im,(a,b),im)
 d.text((a,10),p.stem,fill='white')
 for x in range(780,961,10):
  u=a+(x-x0)*2
  d.text((u,b+im.height+1),str(x)[-2:],font=font,fill='#94abb7')
  d.line((u,b,u,b+im.height),fill='#53616a',width=1)
 for y in range(240,391,10):
  v=b+(y-y0)*2
  d.text((a+im.width+4,v-7),str(y),font=font,fill='#dbd5b7')
  d.line((a,v,a+im.width,v),fill='#53616a',width=1)
out.crop((0,0,840,405)).save(root/'leg_matte_grid.png')


