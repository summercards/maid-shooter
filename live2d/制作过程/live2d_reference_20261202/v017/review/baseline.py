from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
root=Path(__file__).resolve().parents[2]
src=root/'v016'
out=Path(__file__).resolve().parent
keys=('skirt_front','skirt_back','skirt_lace','skirt_lace_back')
layout=json.loads((src/'live2d_reference_atlas_v016.json').read_text('utf8'))
atlas=Image.open(src/'live2d_reference_atlas_v016.png').convert('RGBA')
expected={}
canvas=Image.new('RGB',(1268,515),'#161c25')
d=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
for i,k in enumerate(keys):
    box=layout['rectangles'][k]['rect']
    p=atlas.crop(box)
    m=np.asarray(p)[:,:,3]>=128
    labels,n=ndimage.label(m)
    comps=sorted(np.bincount(labels.ravel())[1:],reverse=True)
    yy,xx=np.nonzero(m)
    xx0,xx1,yy0,yy1=xx.min().item(),xx.max().item(),yy.min().item(),yy.max().item()
    pivot_w=int((xx0+xx1)/2)
    range_px=12
    profile=[]
    spl=max(1,int((xx1-xx0)/12))
    for x in range(xx0,xx1+1,spl):
        Y,X=np.nonzero(m[:,x:min(x+spl,xx1+1)])
        if len(Y):profile.append([x,int(Y.min()),int(Y.max())])
    expected[k]={'atlas_rect':box,'atlas_crop_size':p.size,'opaque_bbox':[xx0,yy0,xx1+1,yy1+1],
                 'max_islands':list(map(int,comps[:8])),'column_envelopes':profile,'frames':{}}
    x=12+i*314
    d.text((x,10),k,fill='white',font=font)
    plate=Image.new('RGB',(300,210),'#323f50')
    p.thumbnail((296,203),Image.Resampling.LANCZOS)
    plate.paste(p,((300-p.width)//2,(210-p.height)//2),p)
    canvas.paste(plate,(x,40))
    for row,frame in enumerate((4,6)):
        f=Image.open(src/'renders_atlas'/f'{k}_{frame:02d}.png').convert('RGBA')
        alpha=np.asarray(f)[:,:,3]>=128
        yy,xx=np.where(alpha)
        expected[k]['frames'][frame]={'bbox':[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],'opaque':int(alpha.sum())}
        y=260+row*125
        d.text((x,y),f'Solo frame {frame}',fill='#dbe7f8',font=font)
        f=f.crop((595,145,986,486))
        f.thumbnail((285,98))
        plate=Image.new('RGB',(300,99),'#303846')
        plate.paste(f,((300-f.width)//2,0),f)
        canvas.paste(plate,(x,y+22))
(out/'base_stats.json').write_text(json.dumps(expected,indent=2),encoding='utf8')
canvas.save(out/'base_skirt_alpha.png')
print(json.dumps({k:(v['atlas_crop_size'],v['opaque_bbox'],v['max_islands'],v['frames']) for k,v in expected.items()}))

