from pathlib import Path
import sys,json
r=Path(__file__).parent
sys.path.insert(0,str(r.parent.parent/"_pydeps"))
import cv2
import numpy as np
owner=r.parent.parent
s= cv2.imread(sys.argv[1])
t=s[:,:,2]
red=(s[:,:,2]>215)&(s[:,:,1]<145)&(s[:,:,0]<145)&(
    s[:,:,2].astype(np.int16)-s[:,:,1].astype(np.int16)>45)
# Mask red drawn pixels when matching source features; use known drawing rectangles separately.
mask=np.ones(t.shape,np.uint8)*255
boxes=[(133,87,178,120),(252,113,296,145),(307,138,361,188),(359,192,386,221)]
for a,b,c,d in boxes:
    mask[b-2:d+2,a-2:c+2]=0
sift=cv2.SIFT_create(nfeatures=5000,contrastThreshold=.012,edgeThreshold=12)
ks,ds=sift.detectAndCompute(cv2.cvtColor(s,cv2.COLOR_BGR2GRAY),mask)
opt=[]
for q in sorted((owner/"v009"/"renders").glob("frame_*.png")):
 a=cv2.imdecode(np.fromfile(str(q),dtype=np.uint8),cv2.IMREAD_COLOR)
 gray=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
 kt,dt=sift.detectAndCompute(gray,None)
 matches=cv2.BFMatcher().knnMatch(ds,dt,2)
 good=[m for m,n in matches if m.distance < .73*n.distance]
 if len(good)<6: continue
 f=np.float32([ks[m.queryIdx].pt for m in good])
 g=np.float32([kt[m.trainIdx].pt for m in good])
 aff,status=cv2.estimateAffinePartial2D(f,g,method=cv2.RANSAC,ransacReprojThreshold=3.0,maxIters=4000,confidence=.998)
 if aff is not None:
  opt.append((int(status.sum()),q.name,aff.tolist()))
opt.sort(key=lambda x:x[0],reverse=True)
if not opt: raise RuntimeError("no matching scene")
p,name,A=opt[0]
rects=[]
P=np.asarray(A)
for x0,y0,x1,y1 in boxes:
 corners=np.array([[x0,y0,1],[x1,y1,1]],float)@P.T
 rects.append(np.rint(corners).astype(int).tolist())
result={"native_match":name,"points":p,"screen_to_native":A,"boxes_screen":boxes,"boxes_world":rects,"ranking":opt[:5]}
print(json.dumps(result,indent=2))
(r/"annotation_registration.json").write_text(json.dumps(result,indent=2))


