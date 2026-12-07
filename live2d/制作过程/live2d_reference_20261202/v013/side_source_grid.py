from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import numpy as np
src=root.parent/"v012/source"
m=json.loads((src/"layers.json").read_text("utf8"))
region=(885,318,1000,447)
board=Image.new("RGB",(4*237,283),"#19252f")
d=ImageDraw.Draw(board)
for i,k in enumerate(("leg_right","skirt_front","skirt_edge","skirt_lace")):
    row=next(q for q in m["layers"] if q["id"]==k)
    full=Image.new("RGBA",(1672,941))
    full.paste(Image.open(src/row["file"]).convert("RGBA"),tuple(row["bbox"][:2]))
    plate=Image.new("RGBA",(230,258),"#435266")
    plate.alpha_composite(full.crop(region).resize(plate.size))
    x=i*237+3
    board.paste(plate.convert("RGB"),(x,2))
    d.text((x+2,265),k,fill="white")
    for col in range(900,1000,10):
        xp=x+(col-region[0])*2
        d.line((xp,4,xp,258),fill="#707b83")
        d.text((xp,6),str(col),fill="white")
    for line in range(330,447,10):
        yp=2+(line-region[1])*2
        d.line((x,yp,x+227,yp),fill="#707b83")
        d.text((x,yp),str(line),fill="white")
board.save(root/"side_source_grid.png")
