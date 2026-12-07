from PIL import Image,ImageDraw,ImageFont
import sys
p=Image.open(sys.argv[1]).convert('RGBA')
out=Image.new('RGBA',p.size,(60,63,70,255)); out.alpha_composite(p)
d=ImageDraw.Draw(out)
f=ImageFont.truetype(r'C:/Windows/Fonts/consola.ttf',18)
for x in range(0,1447,50):
 d.line((x,105,x,1000),fill=(155,139,130,100),width=1)
for y in range(100,1051,50):
 d.line((0,y,1447,y), fill=(155,139,130,100),width=1)
 for x in (0,400,800,1200):
  d.text((x+3,y+3),f'{x},{y}',font=f,fill='white',stroke_width=2,stroke_fill='black')
for x in range(0,1447,50):
 for y in (275,575,875): d.text((x+3,y+3),str(x),font=f,fill='white',stroke_width=2,stroke_fill='black')
out.convert('RGB').save(sys.argv[2])

