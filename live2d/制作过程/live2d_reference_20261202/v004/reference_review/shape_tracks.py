from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[2]/"_pydeps"))
from PIL import Image
import numpy as np
import json

out=Path(__file__).parent
def coords(mask,box):
    x0,y0,x1,y1=box
    yy,xx=np.nonzero(mask[y0:y1,x0:x1])
    return xx+x0, yy+y0
def points(mask,box):
    x,y=coords(mask,box)
    if not len(x): return None
    return [round(float(np.median(x)),1),round(float(np.median(y)),1)]
def extrema(mask,box):
    x,y=coords(mask,box)
    if not len(x): return None
    return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
tracks=[]
for i,p in enumerate(sorted((out/'frames').glob('*.png'))):
    a=np.asarray(Image.open(p).convert('RGB'),dtype=np.int16)
    r,g,b=a.transpose((2,0,1))
    fg=(g-np.maximum(r,b)<32)
    red=fg&(r>56)&(r-g>23)&(r-b>13)
    skin=(r>170)&(r-g>26)&(r-b>25)&(g>86)
    dark=fg&(r<129)&(g<101)&(b<104)
    tracks.append(dict(frame=i,time=round(i/24,3),
        sole_l=extrema(dark,(240,431,321,480)),
        sole_r=extrema(dark,(526,433,608,480)),
        crown=extrema(fg,(484,20,600,59)),
        elbow=extrema(skin,(550,170,602,218)),
        ribbon=extrema(red,(346,65,474,104)),
        skirt_outer_left=extrema(dark,(306,111,339,188)),
        scope=points(dark,(583,88,627,108))))
(out/'shape_tracks.json').write_text(json.dumps(tracks,indent=2))
for i in [0,8,16,17,18,19,20,21,22,23,24,25,26,27,29,31,32,33,34,35,36,37,39,40,41]:
    t=tracks[i]
    print(i,'feet',t['sole_l'],t['sole_r'],'head',t['crown'],'elbow',t['elbow'],'rib',t['ribbon'],'skirt',t['skirt_outer_left'],'scope',t['scope'])
