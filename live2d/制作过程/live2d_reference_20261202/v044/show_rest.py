from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
for f in (1,10,28):
    dz=Image.open(o.parent/"v043/实渲"/f"frame_{f:03d}.png").convert("RGBA")
    bg=Image.new("RGBA",dz.size,(61,63,69,255));bg.alpha_composite(dz)
    q=bg.convert("RGB")
    d=ImageDraw.Draw(q)
    for x in range(500,1311,50):
        p=round(x*.66); d.line((p,14,p,q.height),fill=(100,132,118)); d.text((p+1,16),str(x),fill=(245,248,247))
    for y in range(50,941,50):
        p=round(y*.66); d.line((319,p,879,p),fill=(100,132,118));d.text((320,p+1),str(y),fill="white")
    q.crop((317,10,880,606)).save(o/f"rest_grid_{f}.jpg",quality=95)
