from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
w=(946,175,1126,250)
report=Image.new("RGB",(w[2]-w[0],3*(w[3]-w[1])))
tiles=[]
for path in (o/"before/frame_01.png",o/"renders/frame_01.png",o/"renders/isolate_torso.png"):
    src=Image.open(path).convert("RGBA").crop(w).resize((720,300),Image.Resampling.BICUBIC)
    bg=Image.new("RGBA",src.size,(45,48,52,255)); bg.alpha_composite(src); d=ImageDraw.Draw(bg,"RGBA")
    for x in range(950,1121,10):
        xx=(x-w[0])*4
        d.line((xx,0,xx,300),fill=(125,225,120,85));d.text((xx+2,0),str(x),fill="white")
    for y in range(180,250,10):
        yy=(y-w[1])*4
        d.line((0,yy,720,yy),fill=(125,225,120,85));d.text((2,yy+1),str(y),fill="white")
    tiles.append(bg)
report=Image.new("RGB",(720,900))
for i,bg in enumerate(tiles):
    report.paste(bg,(0,i*300))
report.save(o/"collar_grid.jpg",quality=96)
