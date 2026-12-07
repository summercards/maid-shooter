from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import ndimage

root=Path(__file__).resolve().parent
layout=json.loads((root.parent/"v015/live2d_reference_atlas_v015.json").read_text("utf8"))
source=Image.open(Path(r"I:/工作项目/shellstrom2/ShellStorm2")/"art_source/characters/live2d_reference_study/live2d_reference_atlas_v015.png").convert("RGBA")
refs={
 "fabric":["skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge","skirt_bow","torso","sock_left","sock_right"],
 "pieces":["neck","arm_far","arm_near","hand_far","hand_near","face","hair_back","hair_front","hair_bow"],
}
doc={}
for group,keys in refs.items():
    guide=Image.new("RGBA",(1024,1024))
    doc[group]={}
    for i,key in enumerate(keys):
        tile=layout['rectangles'][key]['rect']
        tex=source.crop(tile)
        body=tex.getchannel('A').getbbox()
        tex=tex.crop(body)
        c,r=i%3,i//3
        side=1024/3
        w,h=tex.size
        scale=min((side-56)/w,(side-56)/h,2.5)
        nw,nh=round(w*scale),round(h*scale)
        x=round((c+.5)*side-nw/2)
        y=round((r+.5)*side-nh/2)
        guide.paste(tex.resize((nw,nh),Image.Resampling.LANCZOS),(x,y))
        doc[group][key]={"raw_alpha_bbox":[body[0]+tile[0],body[1]+tile[1],body[2]+tile[0],body[3]+tile[1]],
                        "guide_bbox":[x,y,x+nw,y+nh],"guide_cell":[round(c*side),round(r*side),round((c+1)*side),round((r+1)*side)]}
    guide.save(root/f"{group}_guide.png")
(root/"group_guides.json").write_text(json.dumps(doc,indent=2),encoding="utf8")

d={}
for key,meta in layout["rectangles"].items():
    a=np.asarray(source.crop(meta['rect']))[:,:,3]
    m=a>=128
    labels,n=ndimage.label(m)
    counts=sorted(np.bincount(labels.ravel())[1:],reverse=True)
    h=ndimage.binary_fill_holes(m)&~m
    holes,_=ndimage.label(h)
    d[key]={"alpha_components":list(map(int,counts[:8])),
            "holes":list(map(int,sorted(np.bincount(holes.ravel())[1:],reverse=True)[:10]))}
(root/"original_apertures.json").write_text(json.dumps(d,indent=2),encoding="utf8")
print("crop guides ready")

