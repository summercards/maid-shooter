from pathlib import Path
import sys
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np

root=Path(__file__).resolve().parent
days=('renders_original','renders_atlas')
def read(stem,path):
    return Image.open(root/path/(stem+'.png')).convert('RGBA')
def score(stem):
    a,b=(np.asarray(read(stem,p)) for p in days)
    da,db=a[:,:,3]>=128,b[:,:,3]>=128
    union=(da|db).sum()
    raw=a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16)
    overlap=da&db
    return {"alpha_iou":float(overlap.sum()/union) if union else None,
            "rgb_mean_abs_visible_delta":float(np.abs(raw[overlap]).mean()) if overlap.any() else None}
all_scores={f'frame_{i:02}':score(f'frame_{i:02}') for i in range(1,14)}
assert min(r['alpha_iou'] for r in all_scores.values())>.9975,all_scores
assert np.array_equal(np.asarray(read('frame_01',days[1])),np.asarray(read('frame_13',days[1])))
(root/'render_qa_v016.json').write_text(json.dumps({"13_frames":all_scores,"identical_loop_end":True},indent=2),'utf8')

print(json.dumps({"min_alpha_iou":min(r['alpha_iou'] for r in all_scores.values()),
                  "mean_visible_color_change_range":[min(r['rgb_mean_abs_visible_delta'] for r in all_scores.values()),
                                                     max(r['rgb_mean_abs_visible_delta'] for r in all_scores.values())]}))
title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',31)
label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
view=[
 ('合成 第 6 帧','frame_06',(485,64,1310,909)),
 ('裙层和右腿根','frame_06',(602,143,986,488)),
 ('上衣、臂膀与头发','frame_06',(907,70,1225,362)),
 ('酒红裙独立渲染','skirt_front_06',(621,151,977,430)),
]
out=Image.new('RGB',(1644,850),'#141a23')
d=ImageDraw.Draw(out)
d.text((18,14),'同一姿势 · Blender 重绘前后',font=title,fill='white')
for j,path in enumerate(days):
    for i,(caption,stem,box) in enumerate(view):
        x,y=19+i*409,75+j*382
        d.text((x,y),('v015 · ' if j==0 else 'v016 · ')+caption,font=label,fill='#e4ecf8')
        tex=read(stem,path).crop(box)
        board=Image.new('RGB',(390,329),'#37414f')
        ratio=min(board.width/tex.width,board.height/tex.height)
        tex=tex.resize((round(tex.width*ratio),round(tex.height*ratio)),Image.Resampling.LANCZOS)
        board.paste(tex,((390-tex.width)//2,(329-tex.height)//2),tex)
        out.paste(board,(x,y+34))
out.save(root/'blender_paint_review_v016.png',optimize=True)

