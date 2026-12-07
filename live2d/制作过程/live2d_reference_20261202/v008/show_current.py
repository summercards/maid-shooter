from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
was=root.parent/"v007/final_renders"
now=root/"final_renders"
origin=(604,205,787,390)
out=Image.new("RGB",(780,457),"#1f2938")
d=ImageDraw.Draw(out)
for i,(base,label) in enumerate(((was,"V007"),(now,"V008"))):
    for j,(file,sub) in enumerate((("frame_05.png","F5"),("frame_06.png","F6"),
                                  ("frame_07.png","F7"),("layers/skirt_lace_back_06.png","Rear lining F6"))):
        frame=Image.open(base/file).convert("RGBA")
        plate=Image.new("RGBA",(183,185),"#344050")
        plate.alpha_composite(frame.crop(origin))
        x,y=10+j*193,25+i*214
        d.text((x,y-16),f"{label} · {sub}",fill="white")
        out.paste(plate.convert("RGB"),(x,y))
out.save(root/"final_pose_detail.png")

