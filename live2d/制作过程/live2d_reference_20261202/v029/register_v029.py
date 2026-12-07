from pathlib import Path
from PIL import Image, ImageDraw
import json, sys
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import cv2,numpy as np
src=out.parent/"v028/renders"
tmp=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp")
sift=cv2.SIFT_create(2400,contrastThreshold=.018)
matcher=cv2.BFMatcher()
features=lambda rgb,mask=None:sift.detectAndCompute(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),mask)
all_shots={}
for f in range(1,13):
    im=Image.open(src/f"frame_{f*2:02d}.png").convert("RGBA")
    c=Image.new("RGBA",im.size,(60,61,63,255)); c.alpha_composite(im)
    rgb=np.array(c.convert("RGB"))
    all_shots[f]=(rgb,*features(rgb))
ids=["e38ea879-8074-4f52-b131-8b999e9d4202","96605710-a7d0-4820-82b9-3a1df3a5950e","625793cd-21f6-4513-b369-bf8d24967ae7"]
json_out={}
contact=Image.new("RGB",(3*320,223),(42,45,50))
for i,ident in enumerate(ids):
    a=np.array(Image.open(tmp/f"codex-clipboard-{ident}.png").convert("RGB"))
    g=(a[:,:,1]>126)&(a[:,:,1]>a[:,:,0].astype(int)+40)&(a[:,:,1]>a[:,:,2].astype(int)+42)&(a[:,:,0]<125)
    yy,xx=np.where(g)
    tl=(int(xx.min()),int(yy.min()))
    br=(int(xx.max()),int(yy.max()))
    mask=np.full(g.shape,255,np.uint8)
    mask[tl[1]-6:br[1]+6,tl[0]-6:br[0]+6]=0
    ks,ds=features(a,mask)
    rank=[]
    for f,(rgb,k,d) in all_shots.items():
        good=[a for a,b in matcher.knnMatch(ds,d,k=2) if a.distance<b.distance*.75]
        if len(good)<6:continue
        A=np.float32([ks[m.queryIdx].pt for m in good])
        B=np.float32([k[m.trainIdx].pt for m in good])
        affine,inliers=cv2.estimateAffinePartial2D(A,B,method=cv2.RANSAC,ransacReprojThreshold=1.9,maxIters=2500)
        if affine is not None:
            rank.append((int(inliers.sum()),f,affine))
    n,f,T=max(rank,key=lambda t:t[0])
    pts=np.array([tl,(br[0],tl[1]),br,(tl[0],br[1])])@T[:,:2].T+T[:,2]
    box=(int(np.floor(pts[:,0].min())),int(np.floor(pts[:,1].min())),int(np.ceil(pts[:,0].max())),int(np.ceil(pts[:,1].max())))
    im=Image.fromarray(all_shots[f][0])
    ImageDraw.Draw(im).rectangle(box,outline="#43eb66",width=1)
    cx,cy=(sum(box[::2])//2,sum(box[1::2])//2)
    pic=im.crop((cx-64,cy-40,cx+64,cy+40)).resize((314,196),Image.Resampling.NEAREST)
    contact.paste(pic,(i*320+3,4))
    ImageDraw.Draw(contact).text((i*320+9,203),f"Frame {f}, {n} inliers",fill="white")
    json_out[str(f)]={"box":box,"transform":T.tolist(),"registration_inliers":n}
    print(f,box,n)
assert set(json_out)=={"5","7","8"}
(out/"registered_marks.json").write_text(json.dumps(json_out,indent=2),"utf8")
contact.save(out/"registered_marks.jpg",quality=96)

