from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import cv2,numpy as np
v12=root.parent/"v012"
q=json.loads((v12/"registration.json").read_text("utf8"))
rgb=np.asarray(Image.open(q["source_file"]).convert("RGB"))
dst=cv2.warpAffine(rgb,np.asarray(q["matrix"]),(1672,941))
s=np.asarray(dst,dtype=np.int16)
g=s[:,:,1]-np.maximum(s[:,:,0],s[:,:,2])
m=json.loads((v12/"source/layers.json").read_text("utf8"))
row=next(q for q in m["layers"] if q["id"]=="leg_right")
x,t,_,_=row["bbox"]
alpha=np.asarray(Image.open(v12/"source"/row["file"]).convert("RGBA"))[:,:,3]
for y in range(340,449,4):
    outside=np.nonzero((g[y,885:1010]<15))[0]
    print(y,885+outside.max(), x+np.where(alpha[y-t]>=130)[0].max())
