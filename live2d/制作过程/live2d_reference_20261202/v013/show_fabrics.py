from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
paths=(root.parent/"v012/source",root/"source")
m=[{q["id"]:q for q in json.loads((p/"layers.json").read_text("utf8"))["layers"]} for p in paths]
box=(316,211)
board=Image.new("RGB",(1340,526),"#17212c")
d=ImageDraw.Draw(board)
label=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
title=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",25)
d.text((18,10),"四张裙装面片重绘 · 旧版 / 新版",font=title,fill="#edf4ff")
for j,(key,caption) in enumerate((("skirt_front","红前裙"),("skirt_lace","浅前衬"),("skirt_back","红后裙"),("skirt_lace_back","浅后衬"))):
    x=18+j*328
    for i,path in enumerate(paths):
        y=72+i*223
        im=Image.open(path/m[i][key]["file"]).convert("RGBA")
        im.thumbnail((299,199),Image.Resampling.LANCZOS)
        bg=Image.new("RGBA",box,"#374658")
        bg.alpha_composite(im,((box[0]-im.width)//2,(box[1]-im.height)//2))
        board.paste(bg.convert("RGB"),(x,y))
    d.text((x+5,45),caption,font=label,fill="white")
board.save(root/"sprite_repaint_review_v013.png",optimize=True)
