from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
root=Path(__file__).parent
old=root.parent/'v004'/'matched'/'sequence'
for box,name in [((625,191,843,421),'left'),((808,186,1000,426),'right')]:
 panels=[1,3,5,6,7,9]
 w,h=(box[2]-box[0])*2,(box[3]-box[1])*2
 canvas=Image.new('RGBA',((w+18)*3,(h+32)*2),(39,49,64,255))
 d=ImageDraw.Draw(canvas)
 font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",12)
 for j,frame in enumerate(panels):
  x,y=(j%3)*(w+18),(j//3)*(h+32)
  im=Image.open(old/f'frame_{frame:02d}.png').convert("RGBA").crop(box)
  canvas.alpha_composite(im.resize((w,h)),(x+9,y+25))
  d.text((x+13,y+4),f"Frame {frame}",font=font,fill="white")
  for cx in range((box[0]//20+1)*20,box[2],20):
   u=x+9+(cx-box[0])*2
   d.line((u,y+25,u,y+25+h),fill=(62,94,131,100))
   d.text((u,y+13),str(cx),font=font,fill=(173,209,245,255))
  for cy in range((box[1]//20+1)*20,box[3],20):
   v=y+25+(cy-box[1])*2
   d.text((x+9,v),str(cy),font=font,fill=(173,209,245,255),stroke_width=1,stroke_fill=(10,21,31,255))
 canvas.save(root/f"v5_native_{name}_detail.png")

