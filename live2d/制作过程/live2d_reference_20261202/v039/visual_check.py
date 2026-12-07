from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
names=[("V038",o.parent/"v038/实渲"),("V039",o/"实渲")]
frames=[1,12,22,30,34,38]
w,h=279,316
P=Image.new("RGB",(3*(w+10)+10,4*(h+30)+10),(24,27,31))
d=ImageDraw.Draw(P)
for row,(label,folder) in enumerate(names):
    for index,f in enumerate(frames):
        im=Image.open(folder/f"frame_{f:03d}.png").convert("RGBA").crop((317,78,789,601)).resize((w,h),Image.Resampling.LANCZOS)
        bg=Image.new("RGBA",im.size,(57,62,69,255));bg.alpha_composite(im)
        x=10+(index%3)*(w+10)
        y=10+(row*2+index//3)*(h+30)
        P.paste(bg,(x,y))
        d.text((x+4,y+h+3),f"{label} · {f:02d}",font=font,fill="white")
P.save(o/"动作初步对照.png",optimize=True)
