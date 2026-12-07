from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
p=Path(__file__).resolve().parent/"遮挡检查"
box=(1060,135,1260,360)
labels=("全部","近臂原深度","近臂","躯干","遮挡条","腰结","头部")
out=Image.new("RGB",(200*len(labels),255),(53,56,64))
d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
for i,label in enumerate(labels):
    src=Image.open(p/f"{label}.png").convert("RGBA").crop(box)
    out.paste(src,(i*200,30),src)
    d.text((i*200+5,2),label,font=font,fill="white")
out.save(p/"局部图.png")
