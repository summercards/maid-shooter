from pathlib import Path
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parent/"头部检查"
out=Image.new("RGB",(1378,495),(53,56,64))
d=ImageDraw.Draw(out)
for i,f in enumerate((137,173,192,218,228)):
    for j,z in enumerate((.154,.145)):
        x=4+i*275
        y=9+j*243
        xx=865 if f<190 else 839
        im=Image.open(p/f"depth_{f}_{z}.png").convert("RGBA").crop((xx,0,xx+270,215))
        out.paste(im,(x,y),im)
        d.text((x+3,y+220),f"{f} · {z}",fill="white")
out.save(p/"发层近景对照.png")
