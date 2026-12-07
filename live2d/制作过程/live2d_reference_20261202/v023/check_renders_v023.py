from pathlib import Path
from PIL import Image
from layers23 import np, out
import json
renders=out/"renders"
ref=out.parent/"v022/renders_v022"
def frame(p,f):
    return np.array(Image.open(p/("frame_%02d.png"%f)).convert("RGBA"))
start=frame(renders,1)
last=frame(renders,13)
assert np.array_equal(start,last),"Loop boundary color mismatch"
def skin_count(r):
    rgb=r[236:277,675:710,:3].astype(int)
    return int(((rgb[...,0]-rgb[...,1]>29)&(rgb[...,1]>118)&(rgb[...,1]-rgb[...,2]>11)).sum())
before=skin_count(frame(ref,1));after=skin_count(start)
assert before>0 and after<=before*.15,(before,after)
locations=[]
for i in range(1,13):
    a=frame(ref,i);b=frame(renders,i)
    region=(slice(198,408),slice(601,940))
    diff=np.any(a!=b,axis=2)
    outside=diff.copy()
    outside[region]=False
    assert not outside.any(),(i,np.sum(outside))
    locations.append(int(diff.sum()))
record={"loop_boundary":"pixel identical","fore_lining_first_frame_skin_pixels_before":before,
        "fore_lining_first_frame_skin_pixels_after":after,"changed_pixels_in_skirt_roi_by_frame":locations,
        "pixels_changed_outside_skirt_roi":0}
(out/"render_checks_v023.json").write_text(json.dumps(record,indent=2),"utf8")
print(record)

