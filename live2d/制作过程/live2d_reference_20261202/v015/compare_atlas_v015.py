from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
old=root/'renders_original'
new=root/'renders_atlas'
font='C:/Windows/Fonts/msyh.ttc'
title=ImageFont.truetype(font,30)
label=ImageFont.truetype(font,20)

def load(folder,name):
    return Image.open(folder/(name+'.png')).convert('RGBA')

def over(x):
    front=x[:,:,3:4]/255.
    return x[:,:,:3]*front+np.array([51.,61.,74.])*(1.-front)

def metrics(a,b):
    a=np.asarray(a).astype(np.float32)
    b=np.asarray(b).astype(np.float32)
    visible=(a[:,:,3]>15)|(b[:,:,3]>15)
    if not visible.any():
        raise ValueError("no visible pixels")
    diff=np.abs(over(a)-over(b))
    lead=a[:,:,3]>127
    follow=b[:,:,3]>127
    union=(lead|follow).sum()
    return {'rgb_mae_over_gray':round(float(diff[visible].mean()),4),
            'rgb_p95_over_gray':round(float(np.quantile(diff[visible].max(axis=1),.95)),4),
            'alpha_iou_at_128':round(float((lead&follow).sum()/union),6) if union else None,
            'visibility_pixels':int(visible.sum())}

report={}
for p in sorted(new.glob('*.png')):
    a,b=load(old,p.stem),load(new,p.stem)
    if max(a.getchannel('A').getextrema())==max(b.getchannel('A').getextrema())==0:
        report[p.stem]={'invisible_in_both':True}
        continue
    report[p.stem]=metrics(a,b)

all_frames=[report[f'frame_{i:02d}'] for i in range(1,14)]
assert all(r['rgb_mae_over_gray']<2.5 and r['alpha_iou_at_128']>.990 for r in all_frames),all_frames
assert np.array_equal(np.asarray(load(new,'frame_01')),np.asarray(load(new,'frame_13')))
(root/'atlas_render_metrics.json').write_text(json.dumps({'composite_ranges':{
    'rgb_mae_over_gray':[min(r['rgb_mae_over_gray'] for r in all_frames),max(r['rgb_mae_over_gray'] for r in all_frames)],
    'alpha_iou_at_128':[min(r['alpha_iou_at_128'] for r in all_frames),max(r['alpha_iou_at_128'] for r in all_frames)]},
    'closing_frame_identical':True,'metrics':report},indent=2),encoding='utf8')

cols=[
 ('合成 · 第 4 帧','frame_04',(477,57,1312,909)),
 ('裙层 · 第 6 帧','frame_06',(610,155,991,473)),
 ('白色衬裙 · 第 6 帧','skirt_lace_06',(600,177,975,430)),
 ('右大腿 · 第 4 帧','leg_right_04',(735,219,963,435)),
]
canvas=Image.new('RGB',(1632,848),'#141922')
d=ImageDraw.Draw(canvas)
d.text((20,16),'独立贴图与 1024 图集 · Blender 实渲对照',font=title,fill='#f1f3f8',anchor='lt')
for row,folder in enumerate((old,new)):
    top=76+row*382
    for col,(caption,name,bbox) in enumerate(cols):
        left=20+col*404
        d.text((left,top),(('v014 分图' if row==0 else 'v015 图集')+' · '+caption),font=label,fill='#dfe6f0',anchor='lt')
        im=load(folder,name).crop(bbox)
        fit=min(386/im.width,328/im.height)
        im=im.resize((round(im.width*fit),round(im.height*fit)),Image.Resampling.LANCZOS)
        panel=Image.new('RGB',(386,328),'#333d4a')
        panel.paste(im,((386-im.width)//2,(328-im.height)//2),im)
        canvas.paste(panel,(left,top+34))
canvas.save(root/'atlas_render_comparison_v015.png',optimize=True)
print(json.dumps({'frames':len(all_frames),'scaled_rgb_mae_max':max(r['rgb_mae_over_gray'] for r in all_frames),
                 'alpha_iou_min':min(r['alpha_iou_at_128'] for r in all_frames),'source_solos':len(report)-len(all_frames)}))

