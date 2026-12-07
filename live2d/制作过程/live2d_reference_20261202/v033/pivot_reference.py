from pathlib import Path
import json
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
layout=json.loads((o.parent/"v032/head_atlas_v032_layout.json").read_text("utf-8"))
atlas=Image.open(o.parents[2]/layout["image"])
width,height=845,420
board=Image.new("RGB",(width,height*2),(38,41,47))
for idx,n in enumerate(("fringe","side","bow","back")):
    v=layout["parts"][n]
    l,t,r,b=v["screen_box"]
    part=atlas.crop(v["tile"]).resize((round((r-l)*3),round((b-t)*3)),Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",part.size,(59,63,69,255))
    bg.alpha_composite(part)
    draw=ImageDraw.Draw(bg,"RGBA")
    for x in range(int(l//10*10+10),int(r),10):
        d=round((x-l)*3);draw.line((d,0,d,part.height),fill=(127,188,141,90));draw.text((d+1,1),str(x),fill="white")
    for y in range(int(t//10*10+10),int(b),10):
        d=round((y-t)*3);draw.line((0,d,part.width,d),fill=(127,188,141,90));draw.text((2,d+1),str(y),fill="white")
    x,y=[(10,10),(260,10),(510,10),(10,430)][idx]
    board.paste(bg,(x,y))
    ImageDraw.Draw(board).text((x+3,y+part.height+5),n,fill="white")
board.save(o/"发束网格参考.jpg",quality=94)
