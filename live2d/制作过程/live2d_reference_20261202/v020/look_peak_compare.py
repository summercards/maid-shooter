from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys
p=Path(sys.argv[1]); ref=Image.open(sys.argv[2]).convert('RGBA')
A=np.array(ref); c=A[:,:,:3].astype(int); A[:,:,3]=np.clip(255-2.8*(c[:,:,1]-c[:,:,[0,2]].max(axis=2)-9),0,255)
out=Image.new('RGB',(1480,420),'#374251')
d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
src=[(Image.fromarray(A),(190,37,800,500),'目标参考'),(Image.open(p/'baseline/frame_06.png'),(599,144,1004,438),'仅恢复 Z｜第 6 帧'),(Image.open(p/'peak_candidate/frame_06.png'),(599,144,1004,438),'抬摆调整｜第 6 帧')]
for j,(im,box,tag) in enumerate(src):
 x=18+492*j
 d.text((x,10),tag,font=font,fill='white')
 q=im.convert('RGBA').crop(box)
 k=min(456/q.width,350/q.height)
 q=q.resize((round(q.width*k),round(q.height*k)),Image.Resampling.LANCZOS)
 out.paste(q,(x,49),q)
out.save(p/'peak_draft_compare.png')

