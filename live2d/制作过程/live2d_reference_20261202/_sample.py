from PIL import Image
from pathlib import Path
import sys,numpy as np
im=np.asarray(Image.open(sys.argv[1]),dtype=np.float32)
r,g,b=im.transpose(2,0,1)
ex=g-np.maximum(r,b)
for name,box in {'background':(0,0,492,941),'subject':(494,72,1298,899),'near_hand':(1150,250,1280,322),'far_arm':(1050,285,1196,339)}.items():
 x0,y0,x1,y1=box
 print(name,np.percentile(ex[y0:y1,x0:x1],[0,0.01,.1,1,10,20,50,90,99,100]))
for y,xs in [(300,[1050,1080,1100,1120,1140,1150,1155,1160,1170,1190,1220,1240]),(310,[1050,1080,1100,1120,1140,1150,1155,1160,1170,1190,1220,1240]),(260,[1050,1080,1100,1120,1140,1150,1155,1160,1170,1190,1220,1240])]:
 print(y,[(x,tuple(im[y,x].astype(int)),int(ex[y,x])) for x in xs])

