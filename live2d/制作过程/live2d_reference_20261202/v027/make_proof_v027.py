from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
out=Path(__file__).resolve().parent
old=out.parent/"v026/renders"
new=out/"renders"
rect=(611,235,745,378)
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",16)
cw,ch=248,278
def img(path):
    a=Image.open(path).convert("RGBA").crop(rect)
    b=Image.new("RGBA",a.size,(61,63,66,255))
    b.alpha_composite(a)
    return b.convert("RGB").resize((cw-10,ch-24),Image.Resampling.LANCZOS)
canvas=Image.new("RGB",(cw*4,32+ch*3),(31,34,39))
d=ImageDraw.Draw(canvas)
d.text((8,6),"v027 · 12 帧后衬接缝实渲",font=font,fill="white")
for f in range(1,13):
    i=f-1
    x,y=4+cw*(i%4),31+ch*(i//4)
    canvas.paste(img(new/f"frame_{f*2:02d}.png"),(x,y))
    d.text((x,y+ch-22),f"第 {f} 帧",font=font,fill="#e0e6ee")
canvas.save(out/"v027_frame_by_frame.png",optimize=True)
canvas=Image.new("RGB",(cw*4,32+ch*2),(31,34,39))
d=ImageDraw.Draw(canvas)
d.text((8,6),"抬裙接缝实渲对比",font=font,fill="white")
for j,(version,folder,factor) in enumerate((("v026",old,1),("v027",new,2))):
    for i,f in enumerate((4,5,6,7)):
        x,y=4+cw*i,31+ch*j
        canvas.paste(img(folder/f"frame_{f*factor:02d}.png"),(x,y))
        d.text((x,y+ch-22),f"{version} · 第 {f} 帧",font=font,fill="#e0e6ee")
canvas.save(out/"v027_join_comparison.png",optimize=True)

