from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import numpy as np
lroot=root/"source_draft"
m=json.loads((lroot/"layers.json").read_text("utf8"))
t=next(it for it in m["layers"] if it["id"]=="torso")
original=Image.open(root.parent/"reference_chroma_key.png").convert("RGBA")
source=Image.new("RGBA",original.size)
source.paste(Image.open(lroot/t["file"]).convert("RGBA"),t["bbox"][:2])
box=(898,198,995,317)
w,h=(291,357)
board=Image.new("RGB",(w*3+36,h+45),"#303838")
def put(index,im,caption):
    panel=Image.new("RGBA",(w,h),"#265964")
    panel.alpha_composite(im.crop(box).resize((w,h)))
    x=10+index*(w+7)
    board.paste(panel.convert("RGB"),(x,10))
    draw=ImageDraw.Draw(board)
    for p in range(900,994,10):
        xx=x+3*(p-box[0])
        draw.line((xx,10,xx,h+9),fill="#94ada980",width=1)
        draw.text((xx+2,12),str(p),fill="white")
    for p in range(210,313,10):
        yy=10+3*(p-box[1])
        draw.line((x,yy,x+w,yy),fill="#94ada980",width=1)
        draw.text((x+1,yy),str(p),fill="white")
    draw.text((x,h+21),caption,fill="white")
put(0,original,"Original still")
put(1,source,"Packed torso atlas plate")
full=Image.open(root/"draft_renders/frame_01.png").convert("RGBA")
put(2,full,"Composite")
board.save(root/"mount_source_grid.png")
print(t)
