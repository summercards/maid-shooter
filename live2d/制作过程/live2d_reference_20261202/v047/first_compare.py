from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent
out=Image.new("RGB",(920,426),(41,44,51))
d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
for i,f in enumerate((137,192,218,228)):
    for j,folder in enumerate((p.parent/"v046/阶段检查",p/"阶段检查")):
        r=688 if f<160 else 649
        im=Image.open(folder/f"frame_{f:03d}.png").convert("RGBA").crop((r,84,r+205,271))
        x=10+i*229
        y=2+j*212
        out.paste(im,(x,y+20),im)
        d.text((x,y),f"V{46+j:03d} / {f}",font=font,fill="white")
out.save(p/"近侧手臂初检.png")

