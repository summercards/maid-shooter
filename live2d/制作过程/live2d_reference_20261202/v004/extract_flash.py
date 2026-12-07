"""Extract warm flash art from the rear-facing reference frames."""
import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter

x0,y0,x1,y1=629,72,704,176
yy,xx=np.indices((y1-y0,x1-x0))
xx,yy=xx+x0,yy+y0
metadata=[]
for frame, key in ((20,"flash_impact"),(21,"flash_bloom")):
    with Image.open(root/f"rear_frames/rear_{frame:02}.png") as pixels:
        ref=np.asarray(pixels.convert("RGB").crop((x0,y0,x1,y1)),dtype=np.float32)
    r,g,b=ref.transpose(2,0,1)
    alpha=np.clip((r-20)/223,0.,1.)
    # Discard the barrel and the video compression halo around the left edge.
    height_error=np.abs(yy-132)
    feather=np.clip((xx-632-0.14*height_error)/(14.+0.18*height_error),0,1)
    alpha*=feather*feather*(3.-2.*feather)
    dark_core=(xx<640)&(np.abs(yy-132)<7)&(g<172)&(b<125)
    alpha[dark_core]=0.
    alpha*=np.clip((g-69)/105,0,1)
    alpha=gaussian_filter(alpha,(0.62,0.88),mode="constant")
    alpha[alpha<0.014]=0
    painted=np.stack((np.full_like(alpha,255.),179.+72.*alpha,45.+193.*alpha,255.*alpha),axis=-1)
    name=f"{key}.png"
    Image.fromarray(np.rint(painted).astype(np.uint8)).save(root/name,optimize=True)
    metadata.append({"frame_zero_based":frame,"key":key,"file":name,"pivot":[638-x0,132-y0],"px_scale":1.75})
(root/"flash_assets.json").write_text(json.dumps(metadata,indent=2),encoding="utf8")

