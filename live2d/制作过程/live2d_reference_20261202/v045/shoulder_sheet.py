from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent/"肩部验收"
out=Image.new("RGB",(650,173),(53,56,64))
d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
for i,n in enumerate(("全体","颈","身体","肩遮挡面","手臂")):
    im=Image.open(p/f"{n}.png").convert("RGBA").crop((965,109,1089,258))
    out.paste(im,(i*130,24),im)
    d.text((i*130+2,3),n,font=font,fill="white")
out.save(p/"肩部近景.png")
