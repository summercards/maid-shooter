from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import cv2,numpy as np
ref=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-3fd57117-0ae2-4a02-ac6f-593dd6b49050.png")
a=np.array(Image.open(ref).convert("RGB"))
det=cv2.SIFT_create(nfeatures=8000,contrastThreshold=.020)
def features(x):
    v=cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)
    return det.detectAndCompute(v,None)
kp,ds=features(a)
reports=[]
for f in range(1,14):
    b=np.array(Image.open(root.parent/"v012/renders"/f"frame_{f:02}.png").convert("RGBA"))
    image=(b[:,:,:3]*(b[:,:,3:]/255.)+60*(1-b[:,:,3:]/255.)).astype(np.uint8)
    k,d=features(image)
    matches=cv2.BFMatcher().knnMatch(ds,d,k=2)
    ok=[m for m,n in matches if m.distance<n.distance*.72]
    u=np.float32([kp[x.queryIdx].pt for x in ok]);v=np.float32([k[x.trainIdx].pt for x in ok])
    mat,tag=cv2.estimateAffinePartial2D(u,v,ransacReprojThreshold=1.45,method=cv2.RANSAC)
    mask=tag.ravel()>0
    error=np.linalg.norm(u@mat[:,:2].T+mat[:,2]-v,axis=1)
    refs=np.array(((318,242),(391,332)))
    box=refs@mat[:,:2].T+mat[:,2]
    reports.append({"frame":f,"inliers":int(mask.sum()),"error_px":float(np.median(error[mask])),
                    "matrix":mat.tolist(),"annotation_bbox":box.round(2).tolist()})
reports.sort(key=lambda q:(q["inliers"],-q["error_px"]),reverse=True)
(root/"ref_f2_match.json").write_text(json.dumps(reports,indent=2),encoding="utf8")
print(json.dumps(reports[:3]))
