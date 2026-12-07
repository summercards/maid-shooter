from pathlib import Path
import sys
import json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
from scipy import ndimage as ndi
import numpy as np

image=root/"image2/skirt_lace_image2_retarget.png"
rgba=np.asarray(Image.open(image).convert("RGBA")).copy()
fg=rgba[:,:,3]>=144
solids=ndi.binary_fill_holes(fg)
closed=ndi.binary_closing(solids,structure=np.array(((0,1,1,1,0),(1,1,1,1,1),(1,1,1,1,1),(1,1,1,1,1),(0,1,1,1,0)),bool))
yy,xx=np.ogrid[:fg.shape[0],:fg.shape[1]]
target=((solids&~fg)| (closed&~solids))&(xx>185)&(yy>83)
distance,ips=ndi.distance_transform_edt(~fg,return_indices=True)
target&=distance<3.8
rgba[target,:3]=rgba[ips[0][target],ips[1][target],:3]
rgba[target,3]=np.maximum(182,255-np.floor(distance[target]*15)).astype(np.uint8)
output=image.with_name("skirt_lace_image2_clean.png")
Image.fromarray(rgba).save(output)
(root/"image2/fill_cutout_report.json").write_text(json.dumps({"small_right_edge_texels_closed":int(target.sum())}),encoding="utf8")
print(f"petticoat lower rim cleaned: {int(target.sum())} px")

b=root/"build_v010.py"
s=b.read_text("utf8")
s=s.replace('                if layer=="skirt_back":','''                if layer=="skirt_lace" and mode=="lift":
                    primary*=.85
                    trailing*=.85
                if layer=="skirt_back":''')
s=s.replace('        replace(image_node(obj),args.manifest.parent/row["file"])','''        replace(image_node(obj),args.manifest.parent/row["file"])
        obj.name=f'{row["order"]+1:02d}｜{row["name"]}' ''')
b.write_text(s,encoding="utf8")
p=root/"assemble_v010.py"
s=p.read_text("utf8").replace('skirt_lace_image2_retarget.png','skirt_lace_image2_clean.png')
p.write_text(s,encoding="utf8")
