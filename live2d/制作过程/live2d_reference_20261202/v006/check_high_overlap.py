from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image, ImageDraw
names=["full_21","outer_only_16","inner_only_21","underlayer_only_21"]
out=Image.new("RGB",(912,360),"#333b4a")
for i,name in enumerate(names):
    im=Image.open(root/f"high_lift_review/{name}.png").convert("RGBA")
    plate=Image.new("RGBA",(228,320),"#343c48")
    plate.alpha_composite(im.crop((820,188,934,348)).resize((228,320)))
    out.paste(plate.convert("RGB"),(i*228,0))
    ImageDraw.Draw(out).text((i*228+8,330),name,fill="white")
out.save(root/"high_lift_seam_inspect.png")
