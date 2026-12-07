from PIL import Image,ImageDraw
from pathlib import Path
o=Path(__file__).resolve().parent
c=Image.new("RGB",(1460,500),(61,64,68))
d=ImageDraw.Draw(c)
for i,name in enumerate(("crown","fringe","back")):
    im=Image.open(o/(name+"_cutout.png")).convert("RGBA")
    p=Image.new("RGBA",im.size,(39,42,49,255));p.alpha_composite(im)
    for x in range(0,1255,100):
        for y in range(0,1255,100):
            ImageDraw.Draw(p).ellipse((x-3,y-3,x+3,y+3),fill="#46e3aa")
    q=p.resize((470,470),Image.Resampling.LANCZOS).convert("RGB")
    c.paste(q,(i*485,0))
    for t in range(0,13):
        X,i0=i*485+round(t*100*470/1254),round(t*100*470/1254)
        d.text((X,0),str(t*100),fill="white"); d.text((i*485,i0),str(t*100),fill="white")
    d.text((i*485+10,479),name,fill="white")
c.save(o/"source_grid.jpg",quality=96)

