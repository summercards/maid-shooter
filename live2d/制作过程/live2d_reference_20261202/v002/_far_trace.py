from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
p=Path(__file__).parent
m=json.loads((p/'layers/layers.json').read_text(encoding='utf8'))
src=Image.open(p/'reference_chroma_key.png')
img=Image.new("RGBA",(835,530),(36,42,53,255))
box=(990,202,1260,319)
src=src.crop(box).resize((810,351))
img.alpha_composite(src,(12,34))
far=next(a for a in m['layers'] if a['id']=='arm_far')
l,t,r,b=far['bbox']
im=Image.open(p/'layers'/far['file'])
shade=Image.new('RGBA',im.size,(59,160,247,0))
shade.putalpha(im.getchannel('A').point(lambda v:int(v*.64)))
img.alpha_composite(shade.resize((im.width*3,im.height*3)),(12+(l-990)*3,34+(t-202)*3))
d=ImageDraw.Draw(img,'RGBA')
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
for x in range (1000,1260,10):
 xp=12+(x-990)*3
 d.line((xp,34,xp,385),fill=(255,255,255,55))
 d.text((xp-12,20),str(x),fill='white',font=font)
for y in range (210,319,10):
 yp=34+(y-202)*3
 d.line((12,yp,822,yp),fill=(255,255,255,55))
 d.text((15,yp),str(y),fill='white',font=font)
img.save(p/'_far_trace.png')

