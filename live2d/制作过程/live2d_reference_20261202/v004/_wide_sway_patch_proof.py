from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
p=Path(__file__).parent
dirs=[p,p/'wide_sway_trial']
out=Image.new("RGBA",(810,484),(38,49,63,255))
d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
for i,r in enumerate(dirs):
 l=r/'layers'
 m=json.loads((l/'layers.json').read_text(encoding='utf-8'))
 layer=next(a for a in m['layers'] if a['id']=='leg_left')
 im=Image.new('RGBA',tuple(m['canvas']))
 im.alpha_composite(Image.open(l/layer['file']).convert("RGBA"),tuple(layer['bbox'][:2]))
 art=im.crop((629,244,748,379)).resize((280,317),Image.Resampling.LANCZOS)
 x=39+i*390
 out.alpha_composite(art,(x,41))
 d.text((x,10),"V4 sealed" if i==0 else "Optional sway patch",fill='white',font=font)
 rest=Image.open(r/'layers_composite.png')
 cut=rest.crop((626,270,802,375)).resize((182,109))
 out.alpha_composite(cut,(x+18,367))
out.save(p/'wide_sway_trial'/'left_thigh_cutout_proof.png')

