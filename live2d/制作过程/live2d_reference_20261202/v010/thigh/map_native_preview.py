from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
here=Path(__file__).parent
work=here.parent.parent
f=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',14)
board=Image.new('RGBA',(1212,420),(47,54,66,255));g=ImageDraw.Draw(board)
for i,bb in enumerate(json.loads((here/'annotation_registration.json').read_text())['boxes_world']):
 a,b=bb[0];c,d=bb[1]
 img=Image.open(work/'v009/renders/frame_10.png').convert('RGBA')
 x=i*301+14;y=29
 crop=img.crop((a-10,b-10,c+10,d+10))
 crop.thumbnail((272,260))
 if crop.width<200:crop=crop.resize((crop.width*3,crop.height*3))
 board.alpha_composite(crop,(x,y))
 g.text((x,12),str((a,b,c,d)),fill='white',font=f)
board.save(here/'target_boxes_native.png')

