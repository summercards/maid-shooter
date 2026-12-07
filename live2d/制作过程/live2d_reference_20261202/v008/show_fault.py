from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
folder=root.parent/"v007/final_renders"
imgs=[folder/f"frame_06.png"]+[folder/f"layers/{n}_06.png" for n in ("skirt_back","skirt_lace_back","skirt_front","skirt_lace","pelvis")]
box=(590,184,780,395)
result=Image.new("RGB",(6*196,241),"#151d28")
draw=ImageDraw.Draw(result)
for i,f in enumerate(imgs):
    im=Image.open(f).convert("RGBA").crop(box)
    panel=Image.new("RGBA",im.size,"#344050")
    panel.alpha_composite(im)
    x=i*196+4
    result.paste(panel.convert("RGB"),(x,3))
    for k in range(600,776,20):
        xx=x+k-box[0]
        draw.line((xx,3,xx,211),fill="#626363",width=1)
        draw.text((xx,3),str(k),fill="white")
    for k in range(205,393,25):
        yy=k-box[1]+3
        draw.line((x,yy,x+189,yy),fill="#626363",width=1)
        draw.text((x+2,yy),str(k),fill="white")
    draw.text((x+4,222),f.stem,fill="white")
result.save(root/"v007_seam_decomposition.png")
