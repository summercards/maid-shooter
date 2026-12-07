from pathlib import Path
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np,cv2
from PIL import Image,ImageDraw
file=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-3be04bc4-4813-47e9-b3e5-8d1064b2cc52.png")
rgb=np.array(Image.open(file).convert("RGB"))
gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
greens=(rgb[...,0]<=95)&(rgb[...,1]>=135)&(rgb[...,2]<=130)
idx=np.where(greens)
print(rgb.shape,[(i.min(),i.max()) for i in idx])
raw=np.stack((idx[1],idx[0]),axis=1)
mask=np.full_like(gray,255)
mask[158:240,140:212]=0
sift=cv2.SIFT_create(1500,contrastThreshold=.015)
def features(pic,m=None):
    return sift.detectAndCompute(pic,m)
ks,ds=features(gray,mask)
rank=[]
for f in range(1,13):
    im=Image.open(out.parent/"v026/renders"/f"frame_{f:02d}.png").convert("RGBA")
    back=Image.new("RGBA",im.size,(60,61,63,255))
    back.alpha_composite(im)
    gray_ref=np.array(back.convert("L"))
    kr,dr=features(gray_ref)
    matches=cv2.BFMatcher().knnMatch(ds,dr,k=2)
    good=[a for (a,b) in matches if a.distance<b.distance*.77]
    if len(good)<4:continue
    A=np.float32([ks[m.queryIdx].pt for m in good])
    B=np.float32([kr[m.trainIdx].pt for m in good])
    affine,inliers=cv2.estimateAffinePartial2D(A,B,method=cv2.RANSAC,ransacReprojThreshold=2.3,maxIters=2500)
    if affine is None: continue
    score=int(inliers.sum())
    rank.append((score,f,affine))
score,f,T=max(rank,key=lambda k:k[0])
mapped=raw@T[:,:2].T+T[:,2]
print("match",score,f, T.tolist(), mapped.min(0).tolist(),mapped.max(0).tolist())
print("rank",[(s,f) for s,f,_ in sorted(rank,key=lambda t:-t[0])])
coords=mapped.tolist()
fit={"frame":f,"matrix":T.tolist(),"mark":coords}
(out/"annotation_registered.json").write_text(json.dumps(fit),"utf8")
pic=Image.open(out.parent/"v026/renders"/f"frame_{f:02d}.png").convert("RGBA")
back=Image.new("RGBA",pic.size,(60,61,63,255))
back.alpha_composite(pic)
draw=ImageDraw.Draw(back)
for x,y in coords:
    draw.point((round(x),round(y)),fill=(50,228,100,255))
back.crop((594,183,905,418)).resize((622,470),Image.Resampling.NEAREST).convert("RGB").save(out/"mark_registered.jpg",quality=95)


