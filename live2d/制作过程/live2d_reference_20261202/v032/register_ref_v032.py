import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np,cv2
ref=Image.open(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-1df9bbd1-d424-4ba2-a9a5-b8d386a22225.png").convert("RGB")
original=Image.open(o/"before/frame_01.png").convert("RGBA")
base=Image.new("RGBA",original.size,(61,63,68,255));base.alpha_composite(original)
ref2=np.asarray(ref)
m=np.full(ref2.shape[:2],255,np.uint8)
m[:162]=0
m[50:278,446:727]=0
sift=cv2.SIFT_create(2600,contrastThreshold=.012)
k,d=sift.detectAndCompute(cv2.cvtColor(ref2,cv2.COLOR_RGB2GRAY),m)
q,e=sift.detectAndCompute(np.asarray(base.convert("L")),None)
hits=[a for a,b in cv2.BFMatcher().knnMatch(d,e,k=2) if a.distance<b.distance*.75]
A=np.float32([k[x.queryIdx].pt for x in hits]);B=np.float32([q[x.trainIdx].pt for x in hits])
mat,inlier=cv2.estimateAffinePartial2D(A,B,method=cv2.RANSAC,ransacReprojThreshold=3.5,maxIters=4000)
print("reference to Blender",mat,int(inlier.sum()),len(hits))
assert inlier.sum()>16
(o/"reference_alignment.json").write_text(json.dumps({"matrix":mat.tolist(),"inliers":int(inlier.sum())}),"utf8")
# Grid on the supplied silhouette, and on the canonical head at source scale.
art=Image.open(o/"新头部原画.png").convert("RGBA")
bg=Image.new("RGBA",art.size,(52,56,64,255));bg.alpha_composite(art)
grid=Image.new("RGB",(1302,600),(52,56,64))
for index,(img,step,box) in enumerate(((bg.convert("RGB"),75,(70,5,1420,1005)),(ref,15,(445,48,738,270)))):
    x,y,u,v=box
    crop=img.crop(box).resize((650,480),Image.Resampling.LANCZOS)
    X=index*651;Y=22
    grid.paste(crop,(X,Y))
    dr=ImageDraw.Draw(grid)
    for hx in range((x//step+1)*step,u,step):
        lx=X+(hx-x)*650/(u-x)
        dr.text((lx,4),str(hx),fill="#f3f5fd")
        for hy in range((y//step+1)*step,v,step):
            ly=Y+(hy-y)*480/(v-y)
            dr.point((lx,ly),fill="#71edba")
            if hx==(x//step+1)*step:dr.text((X+1,ly),str(hy),fill="#fff")
    dr.text((X+9,520),"Head illustration" if index==0 else "Aligned pose reference",fill="white")
grid.save(o/"alignment_grid_v032.jpg",quality=95)

