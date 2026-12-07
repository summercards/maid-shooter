"""Match the GPT Image 2 garment's closed hem and center seam to the V007 UV fit."""
from pathlib import Path
import sys,json
root=Path(__file__).parent
project=root.parent.parent
sys.path.insert(0,str(project/"_pydeps"))
from PIL import Image
import cv2
import numpy as np

donor=Path(sys.argv[1])
target=project/"v007"/"lift_rasters"/"pelvis_lift.png"
q0=np.asarray(Image.open(target).convert("RGBA"))
q1=np.asarray(Image.open(donor).convert("RGBA"))
def path(mask,ofs):
    edges,_=cv2.findContours(np.uint8(mask),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    contour=max(edges,key=cv2.contourArea).reshape((-1,2))
    return contour+np.array(ofs)
def snap(c,point):
    return int(np.argmin(((c-np.asarray(point))**2).sum(axis=1)))
def align(c,points):
    c=np.roll(c,-snap(c,points[0]),axis=0)
    pa=[snap(c,q) for q in points]
    if not (np.diff(pa)>0).all():
        c=np.concatenate((c[:1],c[1:][::-1]))
        pa=[snap(c,q) for q in points]
    if not (np.diff(pa)>0).all():
        raise RuntimeError(str(pa))
    return c,pa+[len(c)]
def normalize(rim,idx,counts):
    out=[]
    for k,(a,b) in enumerate(zip(idx[:-1],idx[1:])):
        on=np.concatenate((rim[a:b],rim[b%len(rim):b%len(rim)+1]),axis=0)
        d=np.concatenate(([0],np.linalg.norm(np.diff(on,axis=0),axis=1).cumsum()))
        key=np.linspace(0,d[-1],num=counts[k],endpoint=False)
        out.extend(np.stack([np.interp(key,d,on[:,i]) for i in (0,1)],axis=-1).tolist())
    return out

# Landmark order follows the hem clockwise from the camera-left termination,
# over the waist to the right, then along the two curved leg openings.
target_guesses=[(681,254),(714,211),(779,202),(870,236),(925,329),(858,291),(792,341),(742,300)]
model_guesses=[(50,385),(160,214),(466,198),(801,327),(985,711),(730,552),(483,753),(218,487)]
raw_offset=np.array((42,167))
if q1.shape[:2]==(1024,1024):
    p1=list(model_guesses)
else:
    p1=(np.asarray(model_guesses)-raw_offset).tolist()
l0,ix0=align(path(q0[...,3]>=128,(676,196)),target_guesses)
l1,ix1=align(path(q1[...,3]>=128,(0,0)),p1)
counts=[5,5,7,5,6,6,6,6]
a0=normalize(l0,ix0,counts)
a1=normalize(l1,ix1,counts)
c0=[(778,231),(775,254),(776,277),(780,301),(787,324),
    (728,245),(743,265),(849,260),(884,276)]
c1=[(439,251),(420,329),(408,435),(422,548),(451,661),
    (227,284),(247,384),(667,392),(802,432)]
if q1.shape[:2]!=(1024,1024):
    c1=(np.asarray(c1)-raw_offset).tolist()
cfg={
"submitted_model_id":"gpt-image-2",
"reference_file":"codex-clipboard-16f842a3-7ae7-44b3-986e-bf589968c0a3.png",
"model_fabric_landmarks_xy":a1+c1,
"target_fabric_landmarks_xy":a0+c0,
"registration_smoothing":112,
"donor_erosion":2,
"minimum_model_coverage":.87,
"rgb_gain":[.984,.980,1.034],
"rgb_offset":[-3,-4,1],
"match_luma":False,
}
(root/"generated_cloth_landmarks.json").write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding="utf-8")

