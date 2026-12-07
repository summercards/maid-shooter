"""Check silhouette continuity and assemble native sequence preview."""
import argparse
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import cv2
import numpy as np

cli=argparse.ArgumentParser()
cli.add_argument("--draft",action="store_true")
args=cli.parse_args()
mode="draft" if args.draft else "final"
r=root/f"{mode}_renders"
samples=json.loads((root/f"{mode}_native.json").read_text("utf8"))
affine=samples["poses"]["fire"]["from_rest_image_affine"]
baseline=root.parent/"v009/renders"

def read(p):
    with Image.open(p) as image:return image.convert("RGBA")

def frame(n):
    return read(r/f"frame_{n:02}.png")

def median_lift(layer,xs,frames):
    def profile(n):
        raw=np.asarray(read(r/"layers"/f"{layer}_{n:02}.png"))[:,:,3]
        a=cv2.warpAffine(raw,np.linalg.inv(np.asarray(affine[str(n)]))[:2],(1672,941),flags=cv2.INTER_LINEAR)
        coords=[np.flatnonzero(a[:,x]>=120) for x in xs]
        return [ys[-1] if ys.size else 0 for ys in coords]
    rest=profile(1)
    return {n:float(np.median([float(y)-z for y,z in zip(rest,profile(n)) if y and z])) for n in frames}
map={
    "red_front":("skirt_front",range(718,875,5)),
    "pale_front":("skirt_lace",range(717,881,5)),
    "red_back":("skirt_back",range(670,847,5)),
    "pale_back":("skirt_lace_back",range(667,860,5)),
}
poses=(1,4,5,6,7,9,13)
curve={k:median_lift(x,zone,poses) for k,(x,zone) in map.items()}
original=np.asarray(read(baseline/"frame_01.png"))[:,:,3]>128
a=np.asarray(frame(1))
b=np.asarray(frame(13))
same=bool(np.array_equal(a,b))
assert same
solid=a[:,:,3]>128
iou=np.count_nonzero(solid&original)/np.count_nonzero(solid|original)
stable=[]
for x0,y0,x1,y1 in ((487,861,597,904),(1067,870,1165,904)):
    stable.append(max(int(np.count_nonzero(np.any(
        np.asarray(frame(n))[y0:y1,x0:x1]!=a[y0:y1,x0:x1],axis=2))) for n in range(1,14)))
assert stable==[0,0]
assert all(max(sequence.values())>4 and abs(sequence[13])<.1 for sequence in curve.values())
report={"curves":curve,"v009_rest_silhouette_iou":float(iou),"foot_pixel_deltas":stable,"loop_rgba_equal":same}
(root/f"{mode}_appearance.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))

def panel(image,box,size,bg="#354153"):
    p=Image.new("RGBA",size,bg)
    p.alpha_composite(image.crop(box).resize(size,Image.Resampling.LANCZOS))
    return p.convert("RGB")

font_path=Path("C:/Windows/Fonts")
title=ImageFont.truetype(str(font_path/"msyhbd.ttc"),28)
label=ImageFont.truetype(str(font_path/"msyh.ttc"),19)
out=Image.new("RGB",(1352,393),"#17212d")
draw=ImageDraw.Draw(out)
draw.text((20,15),"分段蒙皮 · 前后裙褶的抬起与回落",font=title,fill="#edf3fc")
box=(590,166,1000,473)
for i,(n,caption) in enumerate(((1,"起势"),(5,"外裙抬起"),(6,"浅衬跟随"),(9,"回落"))):
    x=20+i*332
    out.paste(panel(frame(n),box,(318,238)),(x,100))
    draw.text((x,68),f"第 {n} 帧 · {caption}",font=label,fill="#e1edf8")
draw.text((20,357),"外裙和浅衬分四层蒙皮  ·  主褶带动下摆，下摆稍后回落",font=label,fill="#c5d1e2")
out.save(root/f"{mode}_cloth_motion_v010.png",optimize=True)
if not args.draft:
    seq=[panel(frame(n),(472,58,1410,923),(635,586)) for n in range(1,13)]
    seq[0].save(root/"rear_cloth_v010.webp",save_all=True,append_images=seq[1:],loop=0,
                duration=[42,42,41]*4,quality=89,method=5)
