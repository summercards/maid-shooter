import sys,json
from pathlib import Path
from PIL import Image,ImageDraw

out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np,cv2
atlas=np.array(Image.open(out.parents[2]/"live2d_reference_atlas_v023.png").convert("RGBA"),np.float32)/255
results=json.loads((out/"uv_candidate_picks.json").read_text())
s,t=np.meshgrid(np.linspace(0,1,145),np.linspace(0,1,149))
for i,p in enumerate(results[1:],1):
    x,x1,y,y1,h,k=p
    x=x+(x1-x)*t+k*s
    y=y+(y1-y)*t-h*s
    q=cv2.remap(atlas,np.stack([x-.5,y-.5],axis=-1).astype(np.float32),None,cv2.INTER_LINEAR)
    ret=(q[:,:,3]>.55).argmax(1)/145
    print(i,results[i],[round(v,3) for v in ret[::8]],"edge amp",float(np.max(ret)), "opaque",float((q[:,:,3]>.6).mean()))
    m=Image.fromarray(np.uint8(q*255),"RGBA")
    bg=Image.new("RGBA",m.size,(61,66,73,255));bg.alpha_composite(m)
    bg.resize((290,298),Image.Resampling.NEAREST).convert("RGB").save(out/f"strip_{i}.jpg",quality=95)


