from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json

out=Path(__file__).parent
base=out.parent.parent
source=Image.open(base/"reference_chroma_key.png").convert("RGBA")
layers={i["id"]:i for i in json.loads((base/"layers/layers.json").read_text(encoding="utf-8-sig"))["layers"]}
sets=[
("arm",(1030,208,1298,370),("arm_upper_near","arm_fore_near","hand_near","gun","hand_far","arm_upper_far","arm_fore_far")),
("head",(925,154,1152,252),("hair_back","hair_front","hair_bow","face","neck","torso","gun")),
("skirt",(617,165,974,425),("skirt_back","skirt_front","skirt_lace","skirt_edge","pelvis","thigh_left","thigh_right")),
("shoe_l",(485,784,604,899),("sock_left","shoe_left")),
("shoe_r",(1065,784,1164,907),("sock_right","shoe_right")),
]
font=ImageFont.load_default(size=14)
def paste(panel, img, box, xy, scale, step=20):
    x0,y0=xy
    l,t,r,b=box
    img=img.crop(box).resize(((r-l)*scale,(b-t)*scale),Image.Resampling.NEAREST)
    panel.paste(img,(x0,y0),img)
    d=ImageDraw.Draw(panel)
    for u in range((l//step+1)*step,r,step):
        x=x0+(u-l)*scale
        d.line([(x,y0),(x,y0+img.height)],fill=(114,133,153,103),width=1)
        d.text((x+2,y0+1),str(u),fill="#e4eefa",stroke_width=1,stroke_fill="#12161a")
    for v in range((t//step+1)*step,b,step):
        y=y0+(v-t)*scale
        d.line([(x0,y),(x0+img.width,y)],fill=(114,133,153,103),width=1)
        d.text((x0+2,y+1),str(v),fill="#e4eefa",stroke_width=1,stroke_fill="#12161a")
for name,box,parts in sets:
    l,t,r,b=box
    scale=3 if name.startswith("shoe") else 2
    tw,th=(r-l)*scale+12,(b-t)*scale+33
    ncol=3 if len(parts)<4 else 2
    nrow=(len(parts)+ncol)//ncol
    panel=Image.new("RGB",(tw*ncol,th*nrow),"#293b4b")
    for index,part in enumerate(("reference",*parts)):
        x,y=tw*(index%ncol),th*(index//ncol)
        ImageDraw.Draw(panel).text((x+6,y+4),part,fill="white",font=font)
        if part=="reference":
            composed=source
        else:
            spec=layers[part]
            img=Image.open(base/"layers"/spec["file"]).convert("RGBA")
            composed=Image.new("RGBA",source.size)
            composed.paste(img,spec["bbox"][:2])
        paste(panel,composed,box,(x+6,y+25),scale,10 if name.startswith("shoe") else 20)
    panel.save(out/f"v001_{name}_grid.png")
