"""Sample distance fields from the actual skirt and right thigh mattes."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"_pydeps"))
from PIL import Image
import numpy as np
from scipy.ndimage import distance_transform_edt

cli=argparse.ArgumentParser()
cli.add_argument("manifest",type=Path)
cli.add_argument("output",type=Path)
args=cli.parse_args()
manifest=json.loads(args.manifest.read_text("utf-8-sig"))
w,h=manifest["canvas"]
mapped={}
for low_id,field in (("skirt_front","outer"),("leg_right","thigh")):
    item=next(x for x in manifest["layers"] if x["id"]==low_id)
    a=np.asarray(Image.open(args.manifest.parent/item["file"]).convert("RGBA"))[:,:,3]
    left,top,right,bottom=item["bbox"]
    canvas=np.zeros((h,w),bool)
    canvas[top:bottom,left:right]=a>=160
    dist=distance_transform_edt(~canvas)
    mapped[field]=np.minimum(np.rint(dist[150:460:2,600:999:2]*2)/2,70).tolist()
args.output.write_text(json.dumps({"origin":[600,150],"step":2,**mapped},separators=(",",":")),encoding="utf8")

