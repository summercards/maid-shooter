from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent
s=p.parent/'v004'/'wide_sway_trial'/'layers'
m=json.loads((s/'layers.json').read_text(encoding='utf-8'))
parts=['skirt_front','skirt_back','skirt_lace','skirt_edge','pelvis','leg_left','leg_right','torso']
out=Image.new('RGBA',(1072,894),(41,54,65,255));draw=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
for j,part in enumerate(parts):
 e=next(a for a in m['layers'] if a['id']==part)
 im=Image.new('RGBA',m['canvas'])
 im.alpha_composite(Image.open(s/e['file']).convert('RGBA'),e['bbox'][:2])
 if j in {0,1,2,3,7}: box=(866,203,992,405)
 elif j in {4,6}: box=(747,220,873,422)
 else: box=(642,218,768,420)
 x,y=(j%4)*268,(j//4)*446
 cut=im.crop(box).resize((252,404))
 out.alpha_composite(cut,(x+8,y+29))
 draw.text((x+8,y+1),part,font=font,fill='white')
 for X in range((box[0]//20+1)*20,box[2],20):
  px=x+8+(X-box[0])*2
  draw.line((px,y+26,px,y+434),fill=(70,107,131,156))
  draw.text((px,y+14),str(X),font=font,fill=(205,224,236,255))
 for Y in range((box[1]//20+1)*20,box[3],20):
  py=y+29+(Y-box[1])*2
  draw.text((x+6,py),str(Y),font=font,fill=(205,224,236,255),stroke_width=1,stroke_fill=(0,0,0,255))
out.save(p/'v5_material_coordinates.png')

