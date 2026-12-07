from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import sys
p=Path(sys.argv[1])
ref=Image.open(sys.argv[2]).convert('RGBA')
out=Image.new('RGB',(1600,598),'#343e4d')
d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
d.text((26,13),'抬摆目标',font=font,fill='white')
d.text((533,13),'现有第 6 帧｜已修正深度',font=font,fill='white')
a=np.array(ref); c=a[:,:,:3].astype(int); a[:,:,3]=np.clip(255-2.8*(c[:,:,1]-c[:,:,[0,2]].max(axis=2)-9),0,255)
q=Image.fromarray(a).crop((139,10,800,550))
q.thumbnail((480,510),Image.Resampling.LANCZOS)
out.paste(q,(23,50),q)
for j,box in enumerate([(595,140,1005,461),(595,176,1005,448)]):
    src='frame_06' if j==0 else 'skirt_front_06'
    render=Image.open(p/'baseline'/f'{src}.png').convert('RGBA').crop(box)
    k=1.24
    crop=render.resize((round(render.width*k),round(render.height*k)),Image.Resampling.LANCZOS)
    off=537+j*529
    out.paste(crop,(off,50),crop)
    for x in range(620,1000,25):
       xx=round((x-box[0])*k)
       d.line((off+xx,50,off+xx,50+crop.height),fill='#6f7a8b')
       d.text((off+xx+1,52),str(x),fill='white')
    for y in range(175,449,25):
       yy=round((y-box[1])*k)
       if yy<0 or yy>=crop.height:continue
       d.line((off,50+yy,off+crop.width,50+yy),fill='#6f7a8b')
       d.text((off,50+yy+1),str(y),fill='white')
out.crop((0,0,1590,499)).save(p/'reference_preflight_v020.png')

