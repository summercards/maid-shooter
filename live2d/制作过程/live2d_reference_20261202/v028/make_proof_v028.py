from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
out=Path(__file__).resolve().parent
root=out.parents[2]
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",17)
old=out.parent/"v027/renders"
new=out/"renders"
bg=(61,64,68,255)
def img(a,roi,size):
    z=a.convert("RGBA").crop(roi)
    c=Image.new("RGBA",z.size,bg)
    c.alpha_composite(z)
    return c.convert("RGB").resize(size,Image.Resampling.LANCZOS)
roi=(618,255,748,341)
width,height=336,222
sheet=Image.new("RGB",(3*(width+9)+9,3*(height+27)+36),(30,32,37))
d=ImageDraw.Draw(sheet)
d.text((8,6),"白色后衬下缘 · UV 调整前后",font=font,fill="#eeeef1")
for y,(folder,stem,label) in enumerate(((old,"frame","v027"),(new,"frame","v028"),(new,"join_only","接边单层"))):
    for x,f in enumerate((5,6,7)):
        a,b=8+x*(width+9),35+y*(height+27)
        pic=Image.open(folder/f"{stem}_{f*2:02d}.png")
        sheet.paste(img(pic,roi,(width,height)),(a,b))
        d.text((a,b+height+4),f"{label} · 第 {f} 帧",font=font,fill="#e1e4eb")
sheet.save(out/"v028_hem_comparison.png",optimize=True)
Atlas=Image.open(root/"live2d_reference_atlas_v023.png")
coord=(505,425,707,566)
T=3
u,v=Atlas.crop(coord).size
u,v=u*T,v*T
s=Image.new("RGB",(2*(u+16)+8,v+66),(31,33,39))
d=ImageDraw.Draw(s)
old_uv=json.loads((out.parent/"v027/blend_projection_v027.json").read_text())["uv"]
new_uv=json.loads((out/"chosen_uv_v028.json").read_text(encoding="utf-8-sig"))["uv"]
for i,(uv,label) in enumerate(((old_uv,"v027 · 实心布面"),(new_uv,"v028 · 波浪下缘"))):
    a,b=10+i*(u+16),38
    pic=img(Atlas,coord,(u,v))
    s.paste(pic,(a,b))
    V=[(a+T*(x-coord[0]),b+T*(y-coord[1])) for x,y in uv]
    for j in range(0,8,2):
        d.line([V[j],V[j+2],V[j+1],V[j]],fill="#8df6dc",width=2)
        d.line([V[j+1],V[j+2],V[j+3],V[j+1]],fill="#8df6dc",width=2)
    d.text((a,8),label,font=font,fill="white")
s.save(out/"v028_uv_layout.png",optimize=True)
frames=[]
for i in range(2,26):
    a=Image.open(new/f"frame_{i:02d}.png")
    frames.append(img(a,(0,0,*a.size),(1000,563)))
frames[0].save(out/"v028_loop.webp",save_all=True,append_images=frames[1:],
              duration=[21,21,20]*8,loop=0,quality=87,method=5)


