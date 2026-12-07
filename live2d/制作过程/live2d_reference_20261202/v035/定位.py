from pathlib import Path
from PIL import Image,ImageDraw
import sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2,numpy as np
ref=np.asarray(Image.open(o/"肩背标注.png").convert("RGB"))
mask=np.full(ref.shape[:2],255,np.uint8)
mask[164:207,178:230]=0
sift=cv2.SIFT_create(nfeatures=4000,contrastThreshold=.025)
kp,feat=sift.detectAndCompute(cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY),mask)
stats=[]
for f in range(1,14):
    rgba=Image.open(o.parent/"v034"/"验收实渲"/f"whole_{f:02d}.png").convert("RGBA")
    background=Image.new("RGBA",rgba.size,(60,61,64,255))
    background.alpha_composite(rgba)
    b=np.asarray(background.convert("RGB"))
    k1,a=sift.detectAndCompute(cv2.cvtColor(b,cv2.COLOR_RGB2GRAY),None)
    matches=cv2.BFMatcher().knnMatch(feat,a,k=2)
    good=[m for m,n in matches if m.distance<.74*n.distance]
    if len(good)<8:continue
    first=np.asarray([kp[m.queryIdx].pt for m in good])
    second=np.asarray([k1[m.trainIdx].pt for m in good])
    T,inliers=cv2.estimateAffinePartial2D(first,second,method=cv2.RANSAC,ransacReprojThreshold=1.5)
    if T is None: continue
    eps=np.linalg.norm((first@T[:,:2].T+T[:,2])-second,axis=1)[inliers[:,0]>0].mean()
    x,y=T@np.array([202,193,1])
    stats.append((int(inliers.sum()),float(eps),f,float(x),float(y),T,b))
list_stats=sorted(stats,key=lambda r:(-r[0],r[1]))
for l in list_stats: print(l[:5])
n,eps,f,x,y,T,b=list_stats[0]
view=Image.fromarray(b).crop((round(x)-34,round(y)-35,round(x)+47,round(y)+37)).resize((648,576))
d=ImageDraw.Draw(view)
d.rectangle((25*8,22*8,42*8,47*8),outline=(245,90,69),width=2)
view.save(o/"红框定位.png")
