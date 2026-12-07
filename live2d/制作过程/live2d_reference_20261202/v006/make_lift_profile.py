"""Build the hem projection profile from the annotated photograph and actual RGBA masks."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator

cli=argparse.ArgumentParser()
cli.add_argument("manifest",type=Path)
cli.add_argument("annotation",type=Path)
cli.add_argument("output",type=Path)
args=cli.parse_args()
src=json.loads(args.manifest.read_text("utf-8-sig"))
raw=np.array(json.loads(args.annotation.read_text("utf-8-sig"))["curve"],dtype=float)
w,h=src["canvas"]
xs=np.arange(610,985,dtype=float)

def profile(part):
    row=next(it for it in src["layers"] if it["id"]==part)
    a=np.asarray(Image.open(args.manifest.parent/row["file"]).convert("RGBA"))[:,:,3]
    x0,y0,x1,y1=row["bbox"]
    curve=[]
    for x in range(x0,x1):
        ys=np.flatnonzero(a[:,x-x0]>=145)
        if len(ys)>=3:
            curve.append((x+.5, float(ys[0]+y0)+.5,float(ys[-1]+y0)+.5))
    a=np.asarray(curve)
    top=gaussian_filter1d(np.interp(xs,a[:,0],a[:,1]),4.1)
    bottom=gaussian_filter1d(np.interp(xs,a[:,0],a[:,2]),4.1)
    return top,bottom

top,bottom=profile("skirt_front")
inner_top,inner_bottom=profile("skirt_lace")
curve=PchipInterpolator(raw[:,0],raw[:,1],extrapolate=False)
clipped_x=np.clip(xs,raw[0,0],raw[-1,0])
target=curve(clipped_x)
target+=np.where(xs<raw[0,0],(raw[0,0]-xs)*.83,0)
target+=np.where(xs>raw[-1,0],(xs-raw[-1,0])*1.18,0)
pivot=top+np.minimum(8,np.maximum(3,(bottom-top)*.09))
factor=np.clip((target-pivot)/np.maximum(12,bottom-pivot),.25,1.)
def ramp(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)
release=ramp((xs-621)/46)*(1-ramp((xs-880)/65))
f=1-release*(1-factor)
# The pale layer is pulled behind the outer hem. Its finished folded edge
# hangs slightly lower. Keep the small variations of the underlying scallops.
inner_base=np.maximum(inner_top+4,pivot)
inner_target=target+np.clip((inner_bottom-bottom)*.61+11.5,9.5,24.)
p=1-release*(1-np.clip((inner_target-inner_base)/np.maximum(10,inner_bottom-inner_base),.23,1.))
data={"x_origin":int(xs[0]),"curve":raw.tolist(),
      "pivot":pivot.round(3).tolist(),"scale":f.round(5).tolist(),
      "inner_pivot":inner_base.round(3).tolist(),"inner_scale":p.round(5).tolist()}
args.output.write_text(json.dumps(data,separators=(",",":")),encoding="utf8")

