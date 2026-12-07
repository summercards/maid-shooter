from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
a=Image.open(o/"新头部原画.png").convert("RGBA")
x,y,u,v=730,320,1405,1020
q=a.crop((x,y,u,v));bg=Image.new("RGBA",q.size,(58,61,67,255));bg.alpha_composite(q)
draw=ImageDraw.Draw(bg)
for i in range(750,1401,25):
    draw.text((i-x,0),str(i),fill="white")
    for j in range(325,1020,25):
        draw.point((i-x,j-y),fill="#75fad7")
        if i==750:draw.text((0,j-y),str(j),fill="white")
bg.convert("RGB").save(o/"face_split_grid.jpg",quality=97)

