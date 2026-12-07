from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
r=root/"final_renders"
items=[(r/"frame_06.png","Composite")] + [(r/"ownership"/f"{k}_06.png",k) for k in ("leg_left","leg_right","pelvis","torso","skirt_lace")]
out=Image.new("RGB",(240*3,226*2),"#253043")
draw=ImageDraw.Draw(out)
for i,(path,n) in enumerate(items):
    im=Image.open(path).convert("RGBA").crop((652,222,878,416))
    layer=Image.new("RGBA",im.size,"#344153")
    layer.alpha_composite(im)
    x,y=(i%3)*240,(i//3)*226
    out.paste(layer.convert("RGB"),(x+4,y+4))
    draw.text((x+6,y+204),n,fill="white")
out.save(root/"v010_cap_layer_sources.png")
