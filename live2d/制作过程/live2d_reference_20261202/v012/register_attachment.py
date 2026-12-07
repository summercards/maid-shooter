from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
import cv2
import numpy as np
from PIL import Image
fresh=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-4bbc172b-7b4e-472c-993f-5442fae45d50.jpg")
old=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
a=np.array(Image.open(fresh).convert("RGB"))
b=np.array(Image.open(old).convert("RGB"))
def fields(x):
    lum=cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)
    Y,X=np.indices(lum.shape)
    r,g,b=x.astype(np.int16).transpose(2,0,1)
    ok=(g-np.maximum(r,b)<57)
    # Fit immutable anchors above the shoulders or below the leg openings.
    # Outfit changes and the atlas under test cannot influence registration.
    ok &= ((Y<150)&(X>920))|((Y>365)&(Y<925))|((Y<359)&(X>970))
    return cv2.SIFT_create(nfeatures=10000,contrastThreshold=.021).detectAndCompute(lum,ok.astype(np.uint8)*255)
u,z=fields(a); v,q=fields(b)
cand=cv2.BFMatcher().knnMatch(z,q,k=2)
ok=[m for m,n in cand if m.distance<.70*n.distance]
src=np.float32([u[m.queryIdx].pt for m in ok])
dst=np.float32([v[m.trainIdx].pt for m in ok])
matrix,used=cv2.estimateAffine2D(src,dst,method=cv2.RANSAC,ransacReprojThreshold=2.3,maxIters=12000,confidence=.997,refineIters=35)
inlier=used.ravel()>0
error=np.linalg.norm((src@matrix[:,:2].T+matrix[:,2])-dst,axis=1)
assert inlier.sum()>40 and float(np.median(error[inlier]))<1.2
r={
 "source_file":str(fresh),
 "source_sha256":hashlib.sha256(fresh.read_bytes()).hexdigest(),
 "matrix":matrix.tolist(),"pairs":len(ok),
 "inliers":int(inlier.sum()),"median_original_canvas_error_px":float(np.median(error[inlier])),
 "p90_original_canvas_error_px":float(np.percentile(error[inlier],90)),
}
(root/"registration.json").write_text(json.dumps(r,indent=2),encoding="utf8")
print(json.dumps(r))
img=cv2.warpAffine(a,matrix,(1672,941),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
bl=np.concatenate((b[190:426,625:975],img[190:426,625:975]),axis=1)
Image.fromarray(bl).save(root/"registration_crop.png")
