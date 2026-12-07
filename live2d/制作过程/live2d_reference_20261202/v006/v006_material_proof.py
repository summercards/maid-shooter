from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
here=Path(__file__).parent
v5=here.parent/'v004'/'wide_sway_trial'
versions=[v5,here]
ids=['skirt_front','skirt_lace','skirt_back','skirt_edge','leg_left','leg_right','pelvis','torso']
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
out=Image.new('RGBA',(1352,1010),(42,53,66,255)); draw=ImageDraw.Draw(out)
toprow=[Image.open(v/'layers_composite.png').crop((609,135,1000,432)) for v in versions]
for j,img in enumerate(toprow):
 x=14+j*662
 out.alpha_composite(img,(x,22))
 draw.text((x,4),f'V{5+j} rest',font=font,fill='white')
for i,key in enumerate(ids):
 y=343+(i//4)*319; x=(i%4)*338
 for j,root in enumerate(versions):
  s=root/'layers'; m=json.loads((s/'layers.json').read_text(encoding='utf-8'))
  card=next(row for row in m['layers'] if row['id']==key)
  full=Image.new('RGBA',(1672,941))
  full.alpha_composite(Image.open(s/card['file']).convert("RGBA"),tuple(card['bbox'][:2]))
  if key.startswith('skirt'): box=(620,177,980,431)
  elif key.startswith("leg"): box=(640,213,969,448)
  elif key=="torso": box=(865,180,1100,370)
  else: box=(682,203,881,356)
  q=full.crop(box)
  q.thumbnail((159,272),Image.Resampling.LANCZOS)
  out.alpha_composite(q,(x+8+j*165+(157-q.width)//2,y+26+(250-q.height)//2))
  draw.text((x+12+j*165,y+5),f'{key} V{5+j}',font=font,fill='white')
out.save(here/'material_cleanup_proof.png')

