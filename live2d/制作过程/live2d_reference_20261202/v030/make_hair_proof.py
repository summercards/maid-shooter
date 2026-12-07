from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",18)
bg=(61,64,70,255)
box=(914,53,1178,253)
C=Image.new("RGB",(1260,714),(32,34,39))
d=ImageDraw.Draw(C)
d.text((10,8),"发片对位 · Blender 母版与新发 · 实渲",font=font,fill="white")
def img(folder,name,crop,wh):
    a=Image.open(o/folder/(name+".png")).convert("RGBA").crop(crop)
    b=Image.new("RGBA",a.size,bg); b.alpha_composite(a)
    b=b.convert("RGB")
    b.thumbnail(wh,Image.Resampling.LANCZOS)
    return b.resize((wh[0],round(b.height*wh[0]/b.width)),Image.Resampling.LANCZOS)
def panel(folder,name,i,j,label,crop=box):
    x,y=8+420*i,38+330*j
    a=img(folder,name,crop,(402,276))
    C.paste(a,(x,y))
    d.text((x,y+a.height+4),label,font=font,fill="#dfe3eb")
panel("before","frame_01",0,0,"原母版 · 第 1 帧")
panel("renders","frame_01",1,0,"替换后 · 第 1 帧")
panel("renders","frame_06",2,0,"替换后 · 第 6 帧")
panel("renders","hair_back_01",0,1,"图 4 · 后发")
panel("renders","hair_crown_01",1,1,"图 2 · 头顶")
panel("renders","hair_fringe_01",2,1,"图 3 · 刘海与耳侧")
C.save(o/"v030_hair_comparison.png",optimize=True)


