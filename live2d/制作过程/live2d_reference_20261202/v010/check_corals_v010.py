from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import numpy as np

def load(path):
    return np.array(Image.open(path).convert("RGBA"),dtype=np.int16)

def cap_area(p):
    a=load(p)[215:336,683:884]
    r,g,b,alpha=a.transpose(2,0,1)
    warm=(r-g>=69)&(r-b>=71)
    return int(np.count_nonzero(warm&(alpha>=155)))

before=cap_area(root/"provisional_corals/pelvis_06.png")
after=cap_area(root/"final_renders/layers/pelvis_06.png")
assert before>800
assert after<.12*before,(before,after)
old=load(root.parent/"v009/renders/frame_01.png")
new=load(root/"final_renders/frame_01.png")
known=load(root/"provisional_corals/frame_06.png")
peak=load(root/"final_renders/frame_06.png")
changed=np.any(known!=peak,axis=2)
xy=np.argwhere(changed)
assert xy.size
assert xy.min(axis=0)[0]>185 and xy.max(axis=0)[0]<413
assert xy.min(axis=0)[1]>620 and xy.max(axis=0)[1]<970
out={"provably_painted_coral_solo_pixels_before":before,"provably_painted_coral_solo_pixels_after":after,
     "v009_original_pose_silhouette_delta_alpha128":int(np.count_nonzero((old[:,:,3]>=128)!=(new[:,:,3]>=128))),
     "pixel_changes_against_provisional_peak":len(xy)}
(root/"art_regressions_v010.json").write_text(json.dumps(out,indent=2),encoding="utf8")
print(json.dumps(out))
