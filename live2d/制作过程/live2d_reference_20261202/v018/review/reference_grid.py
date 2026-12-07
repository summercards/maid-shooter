from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202")
out=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v018/review")
ref=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
src=[ref,root/'v016/renders_atlas/frame_01.png',root/'v017/renders_candidate/frame_01.png']
box=(620,185,975,427)
sheet=Image.new('RGB',(3*720,534),'#222b37')
d=ImageDraw.Draw(sheet)
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",16)
for i,src in enumerate(src):
 x0=i*720+4;y0=24
 im=Image.open(src).convert('RGBA').crop(box)
 # Preserve chroma of the source inside the garment and replace flat green outside.
 raw=np.array(im)
 rgb=raw[...,:3].astype(int)
 raw[(rgb[...,1]-rgb[...,0]>62)&(rgb[...,1]-rgb[...,2]>62),3]=0
 im=Image.fromarray(raw).resize((710,484),Image.Resampling.NEAREST)
 bg=Image.new('RGB',im.size,'#344253'); bg.paste(im,(0,0),im)
 sheet.paste(bg,(x0,y0))
 d.text((x0,4),["reference","v016 f01","v017 f01"][i],font=font,fill='#f0f6ff')
 for cx in range(630,975,20):
  px=x0+(cx-box[0])*2
  d.line((px,y0,px,y0+484),fill='#607282',width=1)
  d.text((px,y0+485),str(cx),font=font,fill='#f0f6ff')
 for cy in range(195,427,20):
  py=y0+(cy-box[1])*2
  d.line((x0,py,x0+709,py),fill='#607282',width=1)
  d.text((x0,py),str(cy),font=font,fill='#f0f6ff')
sheet.save(out/'reference_grid_v018.png',optimize=True)

