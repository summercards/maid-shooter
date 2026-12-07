from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent/"头部检查"
names=["全体","头部合成","脖颈","head_v032_back","head_v032_face","head_v032_fringe","head_v032_side","head_v032_bow"]
out=Image.new("RGB",(1296,506),(24,28,34))
d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
for i,n in enumerate(names):
    x=(i%4)*324+4
    y=(i//4)*252+4
    fg=Image.open(p/f"{n}.png").convert("RGBA").crop((835,0,1153,223))
    d.rectangle((x,y+25,x+317,y+247),fill=(53,56,64))
    out.paste(fg,(x,y+25),fg)
    d.text((x,y+2),n,font=font,fill="white")
out.save(p/"对照.png")
