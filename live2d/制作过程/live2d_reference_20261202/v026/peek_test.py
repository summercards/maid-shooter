from pathlib import Path
from PIL import Image
import sys
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np,cv2
for i in range(4,9):
    load=lambda dir:np.array(Image.open(dir/f"frame_{i:02d}.png").convert("RGBA"),dtype=int)
    a=load(out/"renders")
    b=load(out.parent/"v025/renders")
    roi=(600,200,800,338)
    x,y,u,v=roi
    mask=(np.max(np.abs(a-b),axis=-1)[y:v,x:u]>9).astype(np.uint8)
    cnt,lab,st,_=cv2.connectedComponentsWithStats(mask,8)
    print(i,[(int(r[0]+x),int(r[1]+y),*r[2:].tolist()) for r in st[1:]])

