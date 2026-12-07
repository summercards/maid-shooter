from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
from hashlib import sha256
root=Path(__file__).resolve().parents[1]
out=Path(__file__).resolve().parent
ref=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
raw=np.array(Image.open(ref).convert("RGBA"))
# Green-screen source isolation. Rendering coordinates match the artwork's 1672x941 canvas.
rgb=raw[:,:,:3].astype(int)
green=(rgb[:,:,1]>110)&(rgb[:,:,1]-rgb[:,:,0]>45)&(rgb[:,:,1]-rgb[:,:,2]>40)
raw[green,3]=0
base=[np.array(Image.open(root/'renders_original'/f'frame_{i:02d}.png').convert('RGBA')) for i in (1,12,13)]
print('sizes',raw.shape,[im.shape for im in base])
assert all(im.shape==raw.shape for im in base)
box=(609,143,988,465)
l,t,r,b=box
roi=np.s_[t:b,l:r]
def matte_bounds(a):
 yy,xx=np.where(a)
 return [int(xx.min()+l),int(yy.min()+t),int(xx.max()+l+1),int(yy.max()+t+1)] if len(xx) else None
def role_rgb(p):
 a=p[:,:,3]>=128
 q=p[:,:,:3].astype(float)
 rs,gs,bs=np.transpose(q,(2,0,1))
 white=a&(rs>130)&(gs/np.maximum(rs,1)>.68)&(bs/np.maximum(rs,1)>.79)&(bs>=.94*gs)
 wine=a&(rs>=25)&(rs<185)&(rs>1.24*gs)&(bs>.96*gs)
 return a,white,wine
def iou(a,b):
 return float((a&b).sum()/max(1,(a|b).sum()))
def md(a,b):
 a=a.astype(float); b=b.astype(float)
 a[:,:,:3]*=a[:,:,3:4]/255
 b[:,:,:3]*=b[:,:,3:4]/255
 delta=np.max(np.abs(a-b),2)
 return {"px_any":int((delta>0).sum()),"px_gt7":int((delta>7).sum()),"maximum":float(np.max(delta))}
m={}
m["frame12_to_01"]={"whole_image":md(base[0],base[1]),"skirt_roi":md(base[0][roi],base[1][roi])}
m["frame13_to_01"]={"whole_image":md(base[0],base[2]),"skirt_roi":md(base[0][roi],base[2][roi])}
base_rep=[role_rgb(x[roi]) for x in [raw]+base]
for i,key in enumerate(("original","frame1","frame12","frame13")):
 roles=base_rep[i]
 m[key]={c:{"bbox":matte_bounds(roles[ix]),"px":int(roles[ix].sum()),"iou_vs_original":iou(base_rep[0][ix],roles[ix])} for ix,c in enumerate(("overall","white_simple","wine_simple"))}
(out/'original_cycle_endpoints_stats.json').write_text(json.dumps(m,indent=2),encoding="utf8")
canvas=Image.new("RGB",(1604,687),"#171d27")
d=ImageDraw.Draw(canvas)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
title=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",29)
d.text((15,11),"原画 · 第 1 帧 · 第 12 帧 · 第 13 帧",font=title,fill='white')
for i,(name,data) in enumerate(zip(("原画","v016 第 1 帧","v016 第 12 帧","v016 第 13 帧"),[raw]+base)):
 x=14+i*396
 d.text((x,58),name,font=font,fill='white')
 plate=Image.new('RGB',(379,322),'#37414f')
 pic=Image.fromarray(data[roi])
 plate.paste(pic,(0,0),pic)
 canvas.paste(plate,(x,86))
 # Contrast all layers on a high visibility background.
 gg=Image.new('RGB',(379,238),'#087b19')
 p=Image.fromarray(data[167:405,l:r])
 gg.paste(p,(0,0),p)
 canvas.paste(gg,(x,420))
canvas.save(out/'original_cycle_endpoints.png',optimize=True)
print(json.dumps(m))

