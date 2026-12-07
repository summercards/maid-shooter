from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image, ImageDraw
names=["full_21","skirt_front_only_21","inner_only_21","skirt_edge_only_21","skirt_back_only_21","torso_only_21","skirt_bow_only_21"]
out=Image.new("RGB",(7*146,278),"#333b4a")
box=(858,213,931,342)
for i,name in enumerate(names):
    im=Image.open(root/f"high_lift_review/{name}.png").convert("RGBA")
    plate=Image.new("RGBA",(146,258),"#343c48")
    plate.alpha_composite(im.crop(box).resize((146,258)))
    out.paste(plate.convert("RGB"),(i*146,0))
    ImageDraw.Draw(out).text((i*146+4,261),name,fill="white")
    print(name,[im.getpixel((x,y)) for x,y in ((881,280),(886,281),(889,289),(891,279),(891,289))])
out.save(root/"high_lift_seam_solomasks.png")
