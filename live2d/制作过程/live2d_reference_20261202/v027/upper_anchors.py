from project_layers import *
from anchor_uv import forward_uv
for f in (1,3,4,5,6,7,8,9,12):
    uv=[(14,938),(15.8,943),(18,944),(17,948),(24,941),(27,935),(31,930),(32,934),(31,939),(30,946)]
    r=[]
    for pt in uv:
        try:r.append((pt,tuple(np.round(forward_uv("skirt_lace",f,np.array(pt)),1))))
        except ValueError:r.append((pt,None))
    print(f,r)

