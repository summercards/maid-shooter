from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
out=Path(__file__).resolve().parent
render=out.parent/"v026/renders"
color=(61,63,66,255)
d=Image.new("RGB",(4*238,3*182),(38,41,45))
guide=json.loads((out/"annotation_registered.json").read_text())["mark"]
for i in range(12):
    im=Image.open(render/f"frame_{i+1:02d}.png").convert("RGBA")
    bg=Image.new("RGBA",im.size,color)
    bg.alpha_composite(im)
    df=ImageDraw.Draw(bg)
    for x in range(620,701,10):
        for y in range(260,361,10):
            df.point((x,y),fill="black")
        df.text((x-1,354),str(x%100),fill="yellow")
    for y in range(260,360,10):
        df.text((612,y),str(y%100),fill="yellow")
    if i==4:
        for x,y in guide:df.point((round(x),round(y)),fill="lime")
    pic=bg.crop((610,238,743,361)).convert("RGB")
    pic=pic.resize((234,160),Image.Resampling.NEAREST)
    x,y=i%4*238,i//4*182
    d.paste(pic,(x,y))
    ImageDraw.Draw(d).text((x+4,y+163),f"frame {i+1}",fill="white")
d.save(out/"v026_all_frames_diagnostics.jpg",quality=96)

