from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
ref=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
v1=root.parent/"layers"
m=json.loads((v1/"layers.json").read_text("utf8"))
s=next(a for a in m["layers"] if a["id"]=="pelvis")
original=Image.open(ref).convert("RGBA")
inside=Image.new("RGBA",original.size)
inside.paste(Image.open(v1/s["file"]).convert("RGBA"),s["bbox"][:2])
box=(665,189,933,365)
out=Image.new("RGB",(1080,370),"#283441")
d=ImageDraw.Draw(out)
for i,(im,text) in enumerate(((original,"Original attachment"),(inside,"Original pelvis source incl. hidden flat skin"))):
    x=6+i*538
    content=Image.new("RGBA",(536,352),"#314055")
    content.alpha_composite(im.crop(box).resize((536,352)))
    out.paste(content.convert("RGB"),(x,3))
    for c in range(680,932,20):
        xx=x+(c-box[0])*2
        d.line((xx,3,xx,352),fill="#56606d")
        d.text((xx,3),str(c),fill="white")
    for y in range(200,361,20):
        row=3+(y-box[1])*2
        d.line((x,row,x+535,row),fill="#56606d")
        d.text((x,row),str(y),fill="white")
    d.text((x+6,355),text,fill="white")
out.save(root/"reference_bilateral_grid.png")
print(s)
