from pathlib import Path
from PIL import Image,ImageDraw
import json
o=Path(__file__).resolve().parent
data=json.loads((o/"投影.json").read_text("utf-8"))
box=(897,170,949,218)
scale=8
w=(box[2]-box[0])*scale;h=(box[3]-box[1])*scale
entries=[("composite",o/"base_06.png")]+[(k,o/f"solo_{k}.png") for k in data]
board=Image.new("RGB",((w+8)*4,(h+27)*2),(45,48,56))
for i,(k,f) in enumerate(entries):
    im=Image.open(f).convert("RGBA").crop(box).resize((w,h),Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",im.size,(61,63,69,255));bg.alpha_composite(im)
    d=ImageDraw.Draw(bg,"RGBA")
    for x in range(900,949,5):
        px=(x-box[0])*scale
        d.line((px,0,px,h),fill=(140,227,147,85));d.text((px+1,1),str(x),fill="white")
    for y in range(175,218,5):
        py=(y-box[1])*scale
        d.line((0,py,w,py),fill=(140,227,147,85));d.text((1,py+2),str(y),fill="white")
    x=i%4*(w+8);y=i//4*(h+27)
    board.paste(bg,(x,y))
    ImageDraw.Draw(board).text((x+3,y+h+4),k+"  "+str(data[k]["image"] if k in data else ""),fill="white")
board.save(o/"拆层定位.png")
