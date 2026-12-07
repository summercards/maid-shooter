from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json

root=Path(__file__).resolve().parent
image=Image.open(root/'frame1_candidate/frame_01.png').convert('RGBA')
ref=np.array(Image.open(r'C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png').convert('RGBA'))
pixels=ref[:,:,:3].astype(float)
green=pixels[:,:,1]-np.maximum(pixels[:,:,0],pixels[:,:,2])
ref[:,:,3]=np.rint(np.clip((128-green)/120,0,1)*255).astype(np.uint8)
reference=Image.fromarray(ref)
title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',32)
label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
board=Image.new('RGB',(1535,659),'#151c27')
d=ImageDraw.Draw(board)
d.text((20,15),'Blender 第 1 帧 · 换用新图集后的穿着对位',font=title,fill='#eef2f8')
cards=[
 (20,72,465,530,image,(483,67,1308,913),'v018 · 第 1 帧全身'),
 (505,72,493,473,reference,(615,156,986,447),'整身原画 · 裙姿参照'),
 (1018,72,493,473,image,(615,156,986,447),'v018 · 新裙片合成'),
]
for x,y,w,h,source,roi,tag in cards:
    d.text((x,y),tag,font=label,fill='#e5ecf6')
    panel=Image.new('RGB',(w,h),'#354252')
    pic=source.crop(roi)
    ratio=min(w/pic.width,h/pic.height)
    pic=pic.resize((round(pic.width*ratio),round(pic.height*ratio)),Image.Resampling.LANCZOS)
    panel.paste(pic,((w-pic.width)//2,(h-pic.height)//2),pic)
    board.paste(panel,(x,y+32))
board.save(root/'blender_frame1_v018.png',optimize=True)

