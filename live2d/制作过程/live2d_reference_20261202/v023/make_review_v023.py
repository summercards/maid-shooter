from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageOps
from pathlib import Path
w=Path(__file__).resolve().parent
render=w/"renders"
old=w.parent/"v022/renders_v022"
crop=(607,176,984,424)
cols=[("01",crop),("06",crop),("09",crop)]
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",19)
small=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",15)
cw,ch=(420,276)
panel=Image.new("RGB",(3*cw,2*(ch+35)+51),(34,37,43))
draw=ImageDraw.Draw(panel)
draw.text((16,13),"白色前后衬裙修订",font=font,fill="#f3f4f6")
for i,(f,bbox) in enumerate(cols):
    for j,(p,label) in enumerate(((old,"v022"),(render,"v023"))):
        a=Image.open(p/("frame_"+f+".png")).convert("RGBA").crop(bbox)
        x,y=i*cw+9,48+j*(ch+35)
        im=Image.new("RGBA",a.size,(60,62,66,255))
        im.alpha_composite(a)
        im=im.convert("RGB").resize((cw-18,ch),Image.Resampling.LANCZOS)
        panel.paste(im,(x,y))
        draw.text((x,y+ch+5),f"{label} · 第 {int(f)} 帧",font=small,fill="#d8dce6")
panel.save(w/"white_lining_v023_comparison.png",optimize=True)
detail=Image.new("RGB",(952,510), (61,62,65))
d=ImageDraw.Draw(detail)
for i,(f,bbox,label) in enumerate([("01",(675,236,713,282),"首帧左侧搭口"),("05",(767,301,812,350),"第 5 帧腿根"),("06",(748,284,798,337),"第 6 帧腿根")]):
    dx=i*314+13
    for j,p in enumerate((old,render)):
        a=Image.open(p/("frame_"+f+".png")).convert("RGBA").crop(bbox)
        im=Image.new("RGBA",a.size,(61,62,65,255))
        im.alpha_composite(a)
        im=ImageOps.contain(im.convert("RGB"),(288,218),Image.Resampling.LANCZOS)
        y=j*249+26
        detail.paste(im,(dx,y))
        d.text((dx,y-23),f"{label} · v0{22+j}",font=small,fill="#ffffff")
detail.save(w/"v023_local_insets.png",optimize=True)
frames=[]
for f in range(1,13):
    a=Image.open(render/(f"frame_{f:02d}.png")).convert("RGBA")
    a.thumbnail((1000,563),Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",a.size,(58,60,64,255))
    bg.alpha_composite(a)
    frames.append(bg.convert("RGB"))
frames[0].save(w/"white_lining_v023_loop.webp",save_all=True,append_images=frames[1:],duration=[42,41]*6,loop=0,quality=86,method=5)

