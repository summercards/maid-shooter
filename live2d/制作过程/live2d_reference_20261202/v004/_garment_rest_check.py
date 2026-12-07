from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np, json,sys
here=Path(__file__).parent
canvas=Image.new('RGBA',(1050,410),(35,43,53,255))
for i,d in enumerate([here.parent/'v003',here]):
 im=Image.open(d/'layers_composite.png').convert('RGBA').crop((609,135,1000,430))
 im=im.resize((510,384),Image.Resampling.LANCZOS)
 canvas.alpha_composite(im,(10+i*523,22))
d=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
d.text((15,2),'V3 叠合',fill='white',font=font);d.text((538,2),'V4 叠合',fill='white',font=font)
canvas.save(here/'_garment_rest_check.png')

