from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).parent
out=Image.new('RGBA',(1150,578),(37,49,62,255));d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',14)
b=(646,190,994,407)
rows=[("frame_05.png","Full F5"),("frame_06.png","Full F6"),("layers/pelvis_06.png","Pelvis F6 only"),("layers/skirt_lace_06.png","Petticoat F6 only"),("layers/skirt_lace_back_06.png","Rear pale F6 only"),("layers/skirt_front_06.png","Outer F6 only")]
for i,(f,n) in enumerate(rows):
 im=Image.open(p/'final_renders'/f).convert('RGBA')
 x=(i%3)*380+9;y=(i//3)*284+8
 out.alpha_composite(im.crop(b),(x,y+26))
 d.text((x+3,y+1),n,fill='white',font=font)
 for a in range(660,994,20):
  d.text((x+a-b[0],y+12),str(a),fill=(170,207,235,255),font=font)
 for a in range(200,401,20):
  d.text((x+1,y+a-b[1]+25),str(a),fill=(170,207,235,255),font=font)
out.save(p/'thigh'/'_measure_final_cap.png')

