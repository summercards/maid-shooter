from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np
import cv2
import argparse

src_root=HERE.parents[1]/'v004'/'reference_review'/'frames'
filepaths=sorted(src_root.glob('frame_*.png'))
meta=json.loads((HERE/'clipboard_metadata.json').read_text(encoding='utf-8-sig'))
COLS=((3,'figure 1'),(2,'figure 2'),(1,'figure 3'),(0,'figure 4'))
roi=(130,0,790,460)
x0,y0,x1,y1=roi
images=[np.asarray(Image.open(p).convert('RGB')) for p in filepaths]

def shape_channel(rgb):
    # A lightness channel distinguishes details while the green contrast
    # contributes a strong original silhouette against the flat screenshot.
    return cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)

coarse=[cv2.resize(shape_channel(im[y0:y1,x0:x1]),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for im in images]
native=[shape_channel(im[y0:y1,x0:x1]) for im in images]

def find(image,candidates,scales,scale_factor,masters):
    results=[]
    for s in scales:
        t=cv2.resize(shape_channel(image),None,fx=s*scale_factor,fy=s*scale_factor,interpolation=cv2.INTER_AREA)
        if min(t.shape)<15: continue
        for i in candidates:
            fr=masters[i]
            if t.shape[0]>=fr.shape[0] or t.shape[1]>=fr.shape[1]: continue
            m=cv2.matchTemplate(fr,t,cv2.TM_CCOEFF_NORMED)
            _,score,_,(x,y)=cv2.minMaxLoc(m)
            results.append((score,int(i),float(s),round(x/scale_factor+x0),round(y/scale_factor+y0),
                            round(t.shape[1]/scale_factor),round(t.shape[0]/scale_factor)))
    return sorted(results,reverse=True)

p=argparse.ArgumentParser()
p.add_argument('--only',type=int,default=-1)
a=p.parse_args()
matches=[]
for (meta_idx,label) in COLS:
    if a.only>=0 and meta_idx!=a.only: continue
    src=Image.open(meta[meta_idx]['FullName']).convert('RGB')
    pix=np.asarray(src)
    if src.width>500:
        scales=np.arange(.214,.48,.009)
    else:
        scales=np.arange(.74,1.21,.03)
    result=find(pix,range(len(coarse)),scales,.5,coarse)
    best=result[0]
    ids=list(dict.fromkeys(item[1] for item in result[:35]))
    refinement=np.arange(max(.18,best[2]-.016),best[2]+.017,.002)
    finals=find(pix,ids,refinement,1.,native)
    best_score,f,s,x,y,w,h=finals[0]
    record=dict(label=label,file=meta[meta_idx]['Name'], frame=int(f),time=f/24,score=best_score,ratio=s,
                source_bbox=[x,y,x+w,y+h],
                top_unique_frames=list(dict.fromkeys(item[1] for item in finals))[:7])
    print(record,flush=True)
    matches.append((record,src))
 
rows=185
board=Image.new("RGB",(870,rows*len(matches)),"#26303a")
d=ImageDraw.Draw(board)
ft=ImageFont.load_default(size=17)
for row,(data,src) in enumerate(matches):
    y=row*rows
    d.text((8,y+6),f"{data['label']} attachment",fill="white",font=ft)
    d.text((442,y+6),f"source f{data['frame']} / {data['time']:.3f}s / score {data['score']:.3f}",fill="white",font=ft)
    match=Image.fromarray(images[data['frame']]).crop(data['source_bbox'])
    for im,x in ((src,8),(match,442)):
        im.thumbnail((413,148),Image.Resampling.LANCZOS)
        board.paste(im,(x,y+30))
suffix='' if a.only<0 else f'_{a.only}'
board.save(HERE/('rear_reference_matches'+suffix+'.png'))
(HERE/('rear_reference_matches'+suffix+'.json')).write_text(json.dumps([m[0] for m in matches],indent=2),encoding="utf8")

