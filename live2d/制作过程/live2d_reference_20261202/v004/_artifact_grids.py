from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent
m=json.loads((p/'layers/layers.json').read_text(encoding='utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
for name in ('skirt_front','skirt_lace','skirt_edge'):
 l=next(r for r in m['layers'] if r['id']==name)
 b=l['bbox']
 im=Image.open(p/'layers'/l['file'])
 bg=Image.new('RGBA',(1672,941),(35,48,63,255))
 bg.alpha_composite(im,(b[0],b[1]))
 x0,y0,x1,y1=(620,174,978,430)
 q=bg.crop((x0,y0,x1,y1)).resize(((x1-x0)*3,(y1-y0)*3))
 d=ImageDraw.Draw(q,'RGBA')
 for x in range(630,x1,10):
  xq=(x-x0)*3
  d.line((xq,0,xq,q.height),fill=(100,185,244,82))
  d.text((xq+1,3),str(x),font=font,fill='white',stroke_width=1,stroke_fill='black')
  d.text((xq+1,q.height-19),str(x),font=font,fill='white',stroke_width=1,stroke_fill='black')
 for y in range(180,y1,10):
  yq=(y-y0)*3
  d.line((0,yq,q.width,yq),fill=(100,185,244,82))
  d.text((5,yq+1),str(y),font=font,fill='white',stroke_width=1,stroke_fill='black')
  d.text((q.width-26,yq+1),str(y),font=font,fill='white',stroke_width=1,stroke_fill='black')
 q.save(p/f'_artifact_{name}.png')

