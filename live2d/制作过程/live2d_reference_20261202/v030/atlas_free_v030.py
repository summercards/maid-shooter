from pathlib import Path
import sys,json
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
layout=json.loads((out.parent/"v018/live2d_reference_atlas_v018.json").read_text("utf8"))["rectangles"]
print([(k,layout[k]["rect"],layout[k]["allocation"]) for k in ("hair_front","hair_back","hair_bow")])
a=np.array(Image.open(out/"source_packed.png").convert("RGBA"))
occ=a[...,3]>0
for k,v in layout.items():
    x,y,u,b=v["rect"]
    occ[max(0,y-4):min(1024,b+4),max(0,x-4):min(1024,u+4)]=True
# Find maximum empty windows using integral images, retaining whole existing tile bounds.
import cv2
ii=cv2.integral(occ.astype(np.uint8))
for W,H in [(142,112),(132,105),(126,96),(114,85),(100,73),(80,100),(75,100),(70,96),(96,70),(65,85),(60,80)]:
    S=ii[H:,W:]-ii[:-H,W:]-ii[H:,:-W]+ii[:-H,:-W]
    y,x=np.where(S==0)
    print(W,H,len(x),list(zip(x,y))[:2] if len(x) else [])
    if len(y):
        ind=np.argmax(x+y*.15)
        print("available",int(x[ind]),int(y[ind]))


