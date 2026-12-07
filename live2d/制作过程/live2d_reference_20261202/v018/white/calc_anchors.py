import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import numpy as np, json
root=Path(__file__).parent
w=root.parent.parent
ref=Image.open(sys.argv[1]).convert('RGBA')
print(ref.size)
entries=[
 (ref,(606,168,980,430),"Original"),
 (Image.open(w/'v017/renders_original/frame_01.png'),(606,168,980,430),"v016"),
 (Image.open(w/'v017/renders_candidate/frame_01.png'),(606,168,980,430),"v017"),
 (Image.open(w/'v017/renders_original/skirt_lace_01.png'),(606,168,980,430),"near old"),
 (Image.open(w/'v017/renders_original/skirt_lace_back_01.png'),(606,168,980,430),"far old"),
 (Image.open(w/'v017/renders_original/skirt_back_01.png'),(606,168,980,430),"red far old"),
]
f=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",16)
bf=ImageFont.truetype("C:/Windows/Fonts/consolab.ttf",18)
o=Image.new('RGB',(3*574,2*431),'#223348')
d=ImageDraw.Draw(o)
for i,(art,bbox,title) in enumerate(entries):
 a=art.convert('RGBA')
 cut=a.crop(bbox)
 cut=cut.resize((561,393))
 bg=Image.new('RGBA',cut.size,(55,72,84,255));bg.alpha_composite(cut)
 q=ImageDraw.Draw(bg)
 for x in range(620,980,20):
   sx=(x-606)*1.5
   q.line((sx,0,sx,392),fill=(48,138,145,130))
   q.text((sx+1,4),str(x),font=f,fill="white",stroke_width=1,stroke_fill="black")
 for y in range(180,430,20):
   sy=(y-168)*1.5
   q.line((0,sy,560,sy),fill=(48,138,145,130))
   q.text((1,sy+1),str(y),font=f,fill="white",stroke_width=1,stroke_fill="black")
 ox=6+(i%3)*574;oy=28+(i//3)*431
 d.text((ox,oy-24),title,font=bf,fill='white')
 o.paste(bg.convert('RGB'),(ox,oy))
 alpha=np.array(a)[:,:,3]>=128
 print(title, a.size, a.getchannel("A").getbbox())
 if title in ('near old','far old','red far old'):
   for x in range(620,960,20):
     v=np.where(alpha[:,x])[0]
     if len(v): print((x,int(v.min()),int(v.max())),end=' ')
   print()
o.save(root/'white_anchors.png')

