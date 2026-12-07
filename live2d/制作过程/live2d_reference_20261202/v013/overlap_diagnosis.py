from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
base=root.parent/"v012/renders"
imgs=[(base/"frame_02.png","Composite")]+[(root/"probe"/f"{i}_02.png",i) for i in ("leg_right","skirt_front","skirt_back","skirt_edge","skirt_lace")]
box=(875,312,991,469)
out=Image.new("RGB",(6*185,269),"#172632")
d=ImageDraw.Draw(out)
for i,(path,k) in enumerate(imgs):
    im=Image.open(path).convert("RGBA").crop(box).resize((174,235))
    plate=Image.new("RGBA",im.size,"#405262")
    plate.alpha_composite(im)
    x=i*185+4
    out.paste(plate.convert("RGB"),(x,3))
    d.text((x+3,246),k,fill="white")
out.save(root/"frame2_overlap_owners.png")
