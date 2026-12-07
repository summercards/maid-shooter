from PIL import Image,ImageDraw,ImageFont
import sys
p=Image.open(sys.argv[1]).convert('RGBA')
coords=[(65,286,512,620),(419,324,894,558),(800,437,1253,766),(1133,616,1438,978)]
for i,b in enumerate(coords):
 q=p.crop(b)
 z=1.7
 im=Image.new('RGBA',q.size,(55,60,67,255))
 im.alpha_composite(q)
 im=im.resize((round(im.width*z),round(im.height*z)),Image.Resampling.LANCZOS)
 d=ImageDraw.Draw(im)
 f=ImageFont.truetype(r'C:/Windows/Fonts/consola.ttf',12)
 for x in range((b[0]+19)//20*20,b[2],20):
  t=(x-b[0])*z
  d.line((t,0,t,im.height),fill=(117,106,112,78),width=1)
  for y in (10,im.height-15):
   d.text((t,y),str(x),font=f,fill='white',stroke_width=1,stroke_fill='black')
 for y in range((b[1]+19)//20*20,b[3],20):
  t=(y-b[1])*z
  d.line((0,t,im.width,t),fill=(117,106,112,78),width=1)
  for x in (5,im.width-25):
   d.text((x,t),str(y),font=f,fill='white',stroke_width=1,stroke_fill='black')
 im.convert('RGB').save(sys.argv[2]+str(i)+'.png')

