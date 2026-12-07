from pathlib import Path
import runpy,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
z=runpy.run_path(str(o/"prepare_v034.py"))
box=z["spec"]["arm_near"]
grid=z["coord_grid"](box,3)
uv=z["old_plate"]("arm_near",grid)
for x in range(1005,1193,4):
    col=np.argmin(abs(grid[0,:,0]-x))
    r,g,b,a=uv[:,col,:].T
    m=(a>.4)&(r>.72)&(g>.37)&(b>.32)&(r-b>.03)
    ys=grid[:,col,1][m]
    indexes=np.flatnonzero(m)
    if not len(indexes): continue
    groups=np.split(indexes,np.flatnonzero(np.diff(indexes)>1)+1)
    print(x,[(round(float(grid[i[0],col,1]),1),round(float(grid[i[-1],col,1]),1)) for i in groups if len(i)>2])
