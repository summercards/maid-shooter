from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent
bg=(53,56,64)
out=Image.new("RGB",(1418,740),(25,28,35))
d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
for i,f in enumerate((85,137,173,191,202,215,218,228)):
    main=Image.open(p/"阶段检查"/f"frame_{f:03d}.png").convert("RGBA")
    boxx= int(318+(f/192)*114) if f<188 else 432
    patch=main.crop((boxx,0,boxx+350,337))
    x=5+(i%4)*354
    y=5+(i//4)*365
    d.rectangle((x,y,x+350,y+337),fill=bg)
    out.paste(patch,(x,y),patch)
    d.text((x,y+340),str(f),font=font,fill="white")
out.save(p/"阶段局部.png")
