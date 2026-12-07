from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
r=Path(__file__).parent
m=json.loads((r/"source/layers.json").read_text("utf-8"))
keys=("pelvis","leg_left","leg_right")
out=Image.new("RGBA",(1200,675),(39,49,61,255));d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',11)
bb=(678,211,906,348)
z=2.3
for i,k in enumerate(keys):
 q=next(a for a in m['layers'] if a['id']==k)
 lx,ty,rx,by=q['bbox']; cut=Image.open(r/"source"/q["file"]).convert("RGBA")
 full=Image.new("RGBA",m['canvas'])
 full.alpha_composite(cut,(lx,ty))
 px=(i%2)*589+10;py=(i//2)*324+9
 v=full.crop(bb); v=v.resize((round(v.width*z),round(v.height*z)))
 out.alpha_composite(v,(px,py+25))
 d.text((px,py),k,fill='white',font=font)
 for x in range(690,906,10):
  dx=round(px+(x-bb[0])*z)
  d.text((dx,py+13),str(x),fill=(182,218,236,255),font=font)
  d.line((dx,py+25,dx,py+25+v.height),fill=(70,103,142,96))
 for y in range(220,348,10):
  dy=round(py+25+(y-bb[1])*z)
  d.text((px,dy),str(y),fill=(182,214,236,255),font=font)
  d.line((px,dy,px+v.width,dy),fill=(70,103,142,96))
out.save(r/'thigh'/'_v010_cap_atlas.png')

