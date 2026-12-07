from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent
m=json.loads((p/'layers/layers.json').read_text(encoding='utf-8'))
names=('skirt_back','skirt_lace','skirt_front','leg_left','leg_right','pelvis','torso','skirt_edge')
im=Image.new("RGBA",(880,494),(40,51,66,255)); d=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
for i,name in enumerate(names):
 x,y=(i%4)*220,(i//4)*247
 r=next(q for q in m['layers'] if q['id']==name)
 full=Image.new("RGBA",(1672,941))
 full.alpha_composite(Image.open(p/'layers'/r['file']).convert('RGBA'),(r['bbox'][0],r['bbox'][1]))
 box=(620,235,730,354) if name not in ('torso','skirt_edge') else (884,208,994,327)
 crop=full.crop(box).resize((220,238))
 im.alpha_composite(crop,(x,y+9));d.text((x+4,y+1),name,fill='white',font=font)
im.save(p/'_left_parts.png')

