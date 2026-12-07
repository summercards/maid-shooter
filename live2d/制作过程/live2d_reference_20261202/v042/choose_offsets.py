from pathlib import Path
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as n
data=json.loads((o/"原膝部路径.json").read_text("utf8"))
for side in ("left","right"):
    series=[n.array([f[side][key][:2] for f in data]) for key in ("hip","knee","ankle")]
    H,K,A=series
    L,M=data[0][side]["lengths"]
    for dh,dk in ((0,0),(.08,.04),(.10,.045),(.12,.045),(.14,.045),(.10,.02),(.12,.02),(.14,.02),(.16,.02)):
        u=(n.linalg.norm(K-[0,dk]-(H-[0,dh]),axis=1)/L)
        v=(n.linalg.norm(A-(K-[0,dk]),axis=1)/M)
        print(side,dh,dk,[round(x,4) for x in (u.min(),u.max(),v.min(),v.max())])
