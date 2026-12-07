from pathlib import Path
import json,sys
from PIL import Image
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
import cv2

layout=json.loads((o.parent/"v032/head_atlas_v032_layout.json").read_text("utf-8"))
original=o.parents[2]/layout["image"]
atlas=Image.open(original).convert("RGBA")
spec=layout["parts"]["back"]
l,t,r,b=spec["tile"]
x0,y0,x1,y1=spec["screen_box"]
tile=np.asarray(atlas.crop(spec["tile"]),np.uint8)
yy,xx=np.mgrid[:tile.shape[0],:tile.shape[1]].astype(np.float32)
sx=(r-l)/(x1-x0)
sy=(b-t)/(y1-y0)
screen_x=(xx+.5)/sx+x0
screen_y=(yy+.5)/sy+y0
def matte(points):
    dense=np.asarray([((x-x0)*sx,(y-y0)*sy) for x,y in points],np.float32)
    layer=np.zeros(tile.shape[:2],np.float32)
    cv2.fillPoly(layer,[np.int32(dense+.5)],1)
    return cv2.GaussianBlur(layer,(0,0),1.5*sx)
bow=np.asarray(Image.open(o.parent/"v032/分层发片/05_bow.png").convert("RGBA"),np.float32)[...,3]/255
cover=cv2.remap(bow,(screen_x-913)*4-.5,(screen_y-58)*4-.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
# Recover only the rear hairs previously hidden by the tips of the ribbons.
# Take the donor from neighboring hair strands in the same illustration.
upper=matte([(978,147),(985,146),(989,153),(984,163),(979,173),(975,178),
             (965,178),(964,170),(970,163),(973,151)])
lower=matte([(982,177),(992,179),(995,183),(995,193),(997,198),(990,204),
             (980,202),(976,197),(979,193),(980,186)])
coeff=np.maximum(upper,lower)*np.clip((cover-.95)/.048,0,1)
ox=(21.5-7*upper)*sx
oy=(3.0-5*upper)*sy
sample=cv2.remap(tile[...,0:3],xx+ox,yy+oy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
edited=tile.copy()
edited[...,0:3]=np.clip(tile[...,0:3]*(1-coeff[...,None])+sample*coeff[...,None]+.5,0,255).astype(np.uint8)
atlas.paste(Image.fromarray(edited,"RGBA"),(l,t))
atlas.save(o/"live2d_head_atlas_v033.png",optimize=True)
print("Changed rear hair RGB pixels inside ribbon mask:",int(np.count_nonzero(np.any(edited!=tile,axis=2))))
