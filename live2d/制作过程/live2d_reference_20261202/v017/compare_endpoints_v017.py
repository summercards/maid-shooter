from pathlib import Path
import json
import sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np

root=Path(__file__).resolve().parent
reference_source=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
ref=np.array(Image.open(reference_source).convert('RGBA'))
rgb=ref[:,:,:3].astype(float)
green=rgb[:,:,1]-np.maximum(rgb[:,:,0],rgb[:,:,2])
ref[:,:,3]=np.rint(np.clip((128-green)/120,0,1)*255).astype(np.uint8)
original=Image.fromarray(ref)
before=root/'renders_original'
after=root/'renders_candidate'
trace=json.loads((root/'original_fold_guides.json').read_text('utf8'))

def fit_profile(image):
    a=np.asarray(image.convert('RGBA'))[:,:,3]>=128
    y,x=np.nonzero(a)
    last=np.full(a.shape[1],-1000.)
    np.maximum.at(last,x,y)
    return last

def trace_profile(points):
    ys=np.full(1672,-1000.)
    for a,b in zip(points,points[1:]):
        a,b=np.array(a),np.array(b)
        steps=np.linspace(0,1,max(8,abs(a[0]-b[0])*4))[:,None]
        vec=a+steps*(b-a)
        np.maximum.at(ys,np.rint(vec[:,0]).astype(int),vec[:,1])
    return ys

def matching(key):
    a=fit_profile(Image.open(before/(key+'_01.png')))
    b=fit_profile(Image.open(after/(key+'_01.png')))
    g=trace_profile(trace[key]['path'])
    x=np.arange(len(a))
    result={}
    for label,(l,r) in {'body_center':[690,829],'right_drape':[830,938],'measured_span':[684,938]}.items():
        ok=(a>0)&(b>0)&(g>0)&(x>=l)&(x<=r)
        result[label]={'samples':int(ok.sum()),'mean_px_before':round(float(np.abs(a[ok]-g[ok]).mean()),3),
            'mean_px_after':round(float(np.abs(b[ok]-g[ok]).mean()),3)}
    return result

endpoint=[np.array(Image.open(root/f'skirt_endpoint_{i:02}.png').convert('RGBA')) for i in [1,12,13]]
assert np.array_equal(endpoint[0],endpoint[1])
assert np.array_equal(endpoint[0],endpoint[2])
matches={k:matching(k) for k in trace}
for k in trace:
    d=matches[k]['measured_span']
    assert d['mean_px_after']<d['mean_px_before'],(k,d)
(root/'endpoint_comparison_v017.json').write_text(json.dumps({'isolated_skirt_start_and_last_exact':True,
    'duplicate_closing_frame_exact':True,'original_reference_matches':matches},indent=2),'utf8')

sheet=Image.new('RGB',(1645,800),'#141a23')
dr=ImageDraw.Draw(sheet)
title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',32)
label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
dr.text((19,17),'新裙片 · 首尾按照原画的穿着轮廓对齐',font=title,fill='#edf2f8')

def tile(source,box,label_text,x,y,w,h):
    dr.text((x,y),label_text,font=label,fill='#dce7f4')
    pic=source.convert('RGBA').crop(box)
    pic.thumbnail((w,h),Image.Resampling.LANCZOS)
    background=Image.new('RGB',(w,h),'#3a4654')
    background.paste(pic,((w-pic.width)//2,(h-pic.height)//2),pic)
    sheet.paste(background,(x,y+34))

rows=[
    ('原画裙姿',original),
    ('v016 · 第 1 帧',Image.open(before/'frame_01.png')),
    ('v017 · 第 1 帧',Image.open(after/'frame_01.png')),
    ('v017 · 第 12 帧',Image.open(after/'frame_12.png')),
]
for i,(lab,im) in enumerate(rows):
    tile(im,(608,137,992,451),lab,18+i*409,75,389,314)
for i,frame in enumerate((1,4,6,9)):
    im=Image.open(after/f'frame_{frame:02}.png')
    tile(im,(608,137,992,451),f'v017 循环 · 第 {frame} 帧',18+i*409,436,389,314)
sheet.save(root/'blender_skirt_endpoints_v017.png',optimize=True)

print(json.dumps(matches,ensure_ascii=False))

