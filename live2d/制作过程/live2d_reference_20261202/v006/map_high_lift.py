from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path("../_pydeps").resolve()))
import cv2
from PIL import Image
import numpy as np
import json

reference=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-490bd2ae-2561-4543-ad6a-ca0f3276ae8c.png")
rgba=np.array(Image.open(reference).convert("RGB"))
shown=cv2.cvtColor(rgba,cv2.COLOR_RGB2GRAY)
green=((rgba[:,:,1]>155)&(rgba[:,:,1].astype(int)-rgba[:,:,0]>65)&(rgba[:,:,1].astype(int)-rgba[:,:,2]>65))
sift=cv2.SIFT_create()
ka,da=sift.detectAndCompute(shown,(~cv2.dilate(green.astype("uint8"),np.ones((5,5),np.uint8)).astype(bool)).astype("uint8")*255)
best=None
for file in [Path("sequence/frame_01.png"), Path("../v004/matched/sequence/frame_01.png"),Path("sequence/frame_05.png")]:
    tgt=np.array(Image.open(file).convert("RGB"))
    kb,db=sift.detectAndCompute(cv2.cvtColor(tgt,cv2.COLOR_RGB2GRAY),None)
    links=[pair[0] for pair in cv2.BFMatcher().knnMatch(da,db,k=2) if len(pair)==2 and pair[0].distance<.78*pair[1].distance]
    a=np.float32([ka[m.queryIdx].pt for m in links])
    b=np.float32([kb[m.trainIdx].pt for m in links])
    affine,valid=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=4)
    if valid is not None:
        hits=int(valid.sum())
        if best is None or hits>best[0]:
            best=(hits,affine,file,len(links))
ys,xs=np.where(green)
assert best is not None
hits,M,file,total=best
pts=[]
for x in range(int(xs.min()),int(xs.max())+1,8):
    mask=np.abs(xs-x)<=3
    if np.any(mask):
        pts.append([float(np.median(xs[mask])),float(np.median(ys[mask]))])
p=np.array(pts)
project=p @ M[:,:2].T + M[:,2]
result={"screen_size":[int(rgba.shape[1]),int(rgba.shape[0])],"fit_matches":hits,"descriptors":total,
        "source_fit":str(file),"scale_matrix":M.tolist(),"curve":project.round(2).tolist()}
Path("high_lift_reference.json").write_text(json.dumps(result,indent=2),encoding="utf8")
print(json.dumps(result,ensure_ascii=True))

