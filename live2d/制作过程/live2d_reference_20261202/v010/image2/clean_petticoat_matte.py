"""Remove the uniform cyan staging background from the generated petticoat donor."""
from pathlib import Path
from PIL import Image
import json
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/"_pydeps"))
import numpy as np
from scipy import ndimage as ndi

raw=here/'front_petticoat_image2.png'
image=np.asarray(Image.open(raw).convert('RGBA'))
rgb=image[:,:,:3].astype(np.float32)
input_alpha=image[:,:,3]
h,w=rgb.shape[:2]
if np.any(input_alpha < 32):
    alpha=input_alpha.copy()
    prepared=image.copy()
    bg=None
else:
    border=np.concatenate((rgb[:20].reshape(-1,3),rgb[-20:].reshape(-1,3),
                           rgb[:,:20].reshape(-1,3),rgb[:,-20:].reshape(-1,3)),axis=0)
    bg=np.median(border,axis=0)
    r,g,b=rgb.transpose(2,0,1)
    hue=np.minimum(g,b)-r
    bg_hue=min(bg[1],bg[2])-bg[0]
    if bg_hue<30:
        raise ValueError(f"Expected cyan background, got {bg.astype(int).tolist()}.")
    intended=np.clip(1-hue/max(bg_hue,1),0,1)
    lab,count=ndi.label(intended>.55,structure=np.ones((3,3),dtype=bool))
    sizes=np.bincount(lab.ravel())
    sizes[0]=0
    component=lab==int(np.argmax(sizes))
    if not component.any() or component.sum()<900:
        raise ValueError("No dominant cloth object found.")
    support=ndi.binary_dilation(component,iterations=3)
    inner=ndi.binary_erosion(component,iterations=3)
    alpha_f=np.where(inner,1,np.where(support,intended,0))
    alpha_f=np.where(alpha_f>=.992,1,alpha_f)
    alpha=np.round(alpha_f*255).astype(np.uint8)
    denom=np.maximum(alpha_f,.05)[...,None]
    corrected=np.round(np.clip((rgb-bg*(1-alpha_f[...,None]))/denom,0,255)).astype(np.uint8)
    prepared=np.dstack((corrected,alpha))
mask=alpha>0
yy,xx=np.nonzero(mask)
pad=5
box=[max(0,int(xx.min())-pad),max(0,int(yy.min())-pad),
     min(w,int(xx.max())+pad+1),min(h,int(yy.max())+pad+1)]
x0,y0,x1,y1=box
Image.fromarray(prepared[y0:y1,x0:x1]).save(here/'front_petticoat_rgba.png')
report={"model":"gpt-image-2","input":raw.name,"canvas_size":[w,h],"crop_bbox_raw":box,
        "estimated_background_rgb":None if bg is None else [int(x) for x in bg],
        "opaque_pixels":int((alpha>=253).sum()),"feathered_pixels":int(((alpha>=1)&(alpha<=252)).sum())}
(here/'petticoat_image2_matte_report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))

