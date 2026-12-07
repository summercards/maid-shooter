import json,sys
from pathlib import Path
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
qa=json.loads((o/"qa_37.json").read_text("utf-8"))
cfg=json.loads((o/"参考周期拟合.json").read_text("utf-8"))
t=np.arange(75)*.5+8
h=t*2*np.pi/37
A=np.column_stack([np.ones_like(h)]+[fn(k*h) for k in (1,2,3) for fn in (np.sin,np.cos)])
for n in qa["motion_ranges_px"]:
    m=A@np.asarray(cfg["coefficients"][n])
    u=np.asarray([p[n] for p in qa["tracks"]])
    mv=m[:,1]*1.92
    uv=u[:,1]
    print(n,round(float(np.corrcoef(mv,uv)[0,1]),2), int(np.ptp(mv)),int(np.ptp(uv)),np.argmin(mv)/2+1,np.argmin(uv)/2+1)
print("areas",qa["topology_areas_min_max"])
