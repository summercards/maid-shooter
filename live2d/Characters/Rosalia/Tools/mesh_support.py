"""Identify the UV grid cells containing the cutout or its one-texel filtering margin."""
from pathlib import Path
from math import ceil
import json
import cv2
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parents[1]
parts=json.loads((P/'Art/slots.json').read_text())
support={}
for t in parts:
    im=np.array(Image.open(P/t['source']).getchannel('A'))>0
    step=7 if t['name'].startswith(('Hair','Bodice','Hand','Chain','Sleeve','Leg','Skirt')) else 10
    h,w=im.shape;nx=ceil(w/step);ny=ceil(h/step)
    sums=cv2.integral(im.astype('uint8'));cells=[]
    for j in range(ny):
        y0=max(0,int(h*j/ny)-2);y1=min(h,ceil(h*(j+1)/ny)+2)
        for i in range(nx):
            x0=max(0,int(w*i/nx)-2);x1=min(w,ceil(w*(i+1)/nx)+2)
            if sums[y1,x1]-sums[y0,x1]-sums[y1,x0]+sums[y0,x0]:
                cells.append(j*nx+i)
    support[t['key']]=dict(nx=nx,ny=ny,cells=cells)
(P/'Art/mesh_support.json').write_text(json.dumps(support,separators=(',',':')))
