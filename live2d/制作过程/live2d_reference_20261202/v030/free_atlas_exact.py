from pathlib import Path
from PIL import Image,ImageDraw
import sys,json
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np, cv2
a=np.array(Image.open(o/"source_packed.png").convert("RGBA"))
d=json.loads((o/"atlas_used_triangles.json").read_text("utf8"))
m=np.uint8(a[...,3]>0)
for k,tris in d.items():
  for t in tris: cv2.fillConvexPoly(m,np.rint(t).astype(np.int32),1)
m=cv2.dilate(m,np.ones((9,9),np.uint8))
ii=cv2.integral(m)
for W,H in [(112,132),(95,127),(93,114),(85,110),(114,93),(110,85),(96,64),(80,80),(96,70),(64,90),(70,95)]:
    S=ii[H:,W:]-ii[:-H,W:]-ii[H:,:-W]+ii[:-H,:-W]
    y,x=np.where(S==0)
    print(W,H,len(x),list(zip(x,y))[:5] if len(x) else [])
# Draw contact sheet of clear and in-use atlas area.
r=np.uint8((1-m)*80)
img=np.stack([r+30,r+35,r+42],axis=-1)
p=Image.fromarray(img)
p.paste(Image.fromarray(a),(0,0),Image.fromarray(a[...,3]))
p.save(o/"free_atlas.jpg",quality=95)
(o/"active_slot_occupancy.png").write_bytes(b"") if False else None
Image.fromarray(m*255).save(o/"occupied_uv.png")

