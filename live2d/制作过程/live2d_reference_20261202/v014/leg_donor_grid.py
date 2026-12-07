from pathlib import Path
import cv2,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
root=Path(__file__).resolve().parent
reg=json.loads((root.parent/'v012/registration.json').read_text('utf8'))
rgb=np.asarray(Image.open(reg['source_file']).convert('RGB'))
sample=cv2.warpAffine(rgb,np.array(reg['matrix']),(1672,941),flags=cv2.INTER_LINEAR)
x0,x1,y0,y1=765,973,233,421
patch=Image.fromarray(sample).crop((x0,y0,x1,y1)).resize(((x1-x0)*3,(y1-y0)*3))
im=Image.new('RGB',(patch.width+63,patch.height+38),'#1f2630')
im.paste(patch,(8,5))
d=ImageDraw.Draw(im);f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',14)
for x in range(770,971,10):
 u=8+(x-x0)*3;d.text((u-12,patch.height+8),str(x),font=f,fill='white')
 d.line((u,5,u,patch.height+5),fill='#657975')
for y in range(240,421,10):
 v=5+(y-y0)*3;d.text((patch.width+14,v-8),str(y),font=f,fill='white')
 d.line((8,v,patch.width+8,v),fill='#657975')
im.save(root/'leg_donor_grid.png')

