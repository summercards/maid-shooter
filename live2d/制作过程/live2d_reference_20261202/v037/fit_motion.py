from pathlib import Path
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
d=json.loads((o/"视频动作测量.json").read_text("utf-8"))
start=9
period=37
t=np.arange(period+1)/period
def design(t):
    return np.column_stack([np.ones_like(t)]+[fn(2*np.pi*i*t) for i in range(1,4) for fn in (np.sin,np.cos)])
weights=np.diag([0.,.002,.002,.045,.045,.19,.19])
A=design(t)
B=design(np.linspace(0,1,300))
out={}
for name,p in d["compensated"].items():
    p=np.asarray(p)[start:start+period+1,:]
    p=p-t[:,None]*(p[-1]-p[0])
    c=np.linalg.solve(A.T@A+weights,A.T@p)
    y=B@c
    c[0]-=(y.min(0)+y.max(0))/2
    out[name]=c.tolist()
    print(name,np.round(np.ptp(B@c,axis=0),2))
(o/"参考周期拟合.json").write_text(json.dumps({"coefficients":out,"first_reference_frame":start,"period":period,"ratio":1.92},indent=2),"utf-8")
