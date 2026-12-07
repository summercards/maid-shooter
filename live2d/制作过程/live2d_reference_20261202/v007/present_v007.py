"""Compare native first/loop frames, quantify the lifted hem, and prepare review media."""
import argparse
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
import cv2
import numpy as np

cli=argparse.ArgumentParser()
cli.add_argument("--draft",action="store_true")
args=cli.parse_args()
mode="draft" if args.draft else "final"
folder=root/f"{mode}_renders"
motion=json.loads((root/f"{mode}_native.json").read_text("utf8"))["poses"]["fire"]
affine=motion["from_rest_image_affine"]
solo=folder/"layers"
def read(p):
    with Image.open(p) as im:
        return im.convert("RGBA")
def frame(n):
    return read(folder/f"frame_{n:02}.png")
def isolate(name,n):
    return read(solo/f"{name}_{n:02}.png")
def stabilized_alpha(name,n):
    a=np.asarray(isolate(name,n))[:,:,3]
    return cv2.warpAffine(a,np.linalg.inv(np.array(affine[str(n)]))[:2], (1672,941),flags=cv2.INTER_LINEAR)
def bottom(alpha,x):
    y=np.flatnonzero(np.sum(alpha[:,x-2:x+3]>=128,axis=1)>=3)
    return int(y[-1]) if y.size else None
zones={"left_shoulder":(699,757),"center":(760,860),"right_sew":(914,948)}
frames=[frame(i) for i in range(1,14)]
rest=np.asarray(frames[0])
original=np.asarray(read(root.parent/"reference_chroma_key.png"))
last=np.asarray(frames[-1])
check={
    "first_and_duplicate_rgba_equal":bool(np.array_equal(rest,last)),
    "frame12_rgba_changed_pixels_vs_first":int(np.count_nonzero(np.any(rest!=np.asarray(frames[11]),axis=2))),
    "sole_crop_changed_pixels":[],
    "stabilized_hem":{},
    "source_rest":{},
}
for x0,y0,x1,y1 in ((487,861,597,904),(1067,870,1165,904)):
    check["sole_crop_changed_pixels"].append(max(int(np.count_nonzero(np.any(
        rest[y0:y1,x0:x1]!=np.asarray(im)[y0:y1,x0:x1],axis=2))) for im in frames))
assert check["first_and_duplicate_rgba_equal"] and check["sole_crop_changed_pixels"]==[0,0]
for name in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back"):
    base=stabilized_alpha(name,1)
    data={}
    for n in (5,6,7,9):
        nm=stabilized_alpha(name,n)
        stats={}
        for zone,(l,r) in zones.items():
            changes=[]
            for x in range(l,r+1,4):
                y0,y1=bottom(base,x),bottom(nm,x)
                if y0 is not None and y1 is not None:
                    changes.append(y0-y1)
            if changes:
                stats[zone]={"median_up_px":float(np.median(changes)),"samples":len(changes)}
        stats["left_silhouette_outward_px"]=int(np.nonzero(base[193:412]>=128)[1].min() -
                                                     np.nonzero(nm[193:412]>=128)[1].min())
        data[n]=stats
    check["stabilized_hem"][name]=data

if original.shape==rest.shape:
    box=(slice(185,427),slice(617,975))
    a=original[box][:,:,3]>=128
    b=rest[box][:,:,3]>=128
    ab=(a&b)
    check["source_rest"]={"skirt_region_silhouette_iou":float(np.count_nonzero(ab)/np.count_nonzero(a|b)),
                          "overlap_rgb_mean_error":float(np.mean(np.abs(
                              original[box][ab,:3].astype(float)-rest[box][ab,:3].astype(float)
                          )))}

(root/f"{mode}_render_checks_v007.json").write_text(json.dumps(check,indent=2),encoding="utf8")
short=check.copy()
del short["stabilized_hem"]
print(json.dumps(short))
print(json.dumps({name: {n: check["stabilized_hem"][name][n] for n in (5,7)}
                  for name in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back")}))

def plate(image,box,size):
    bg=Image.new("RGBA",size,"#344050")
    bg.alpha_composite(image.crop(box).resize(size,Image.Resampling.LANCZOS))
    return bg.convert("RGB")

font_dir=Path("C:/Windows/Fonts")
title=ImageFont.truetype(str(font_dir/"msyhbd.ttc"),26)
font=ImageFont.truetype(str(font_dir/"msyh.ttc"),18)
panel=(354,277)
box=(595,129,993,441)
board=Image.new("RGB",(1128,418),"#171f2b")
d=ImageDraw.Draw(board)
d.text((21,12),"裙摆回位与错峰提摆 · Blender 实渲",font=title,fill="#f2f4fb")
for i,(n,caption) in enumerate(((1,"第 1 帧 · 原始轮廓"),(5,"第 5 帧 · 酒红外裙带动"),(6,"第 6 帧 · 浅衬裙跟上"))):
    x=21+i*367
    board.paste(plate(frame(n),box,panel),(x,88))
    d.text((x,55),caption,font=font,fill="#e6edf9")
d.text((21,384),"第 12 帧裙骨回位  ·  第 13 帧与第 1 帧像素一致",font=font,fill="#beccdf")
board.save(root/f"{mode}_skirt_phase_v007.png",optimize=True)

panels=Image.new("RGB",(1260,543),"#171f2b")
d=ImageDraw.Draw(panels)
d.text((19,13),"前后四层与腿间垂片 · 单层实渲",font=title,fill="#f2f4fb")
for i,(layer,phrase,peak) in enumerate((("skirt_front","酒红前摆",5),("skirt_lace","浅色前衬",6),
                 ("skirt_back","酒红后摆与垂片",5),("skirt_lace_back","浅色后衬",6))):
    x=20+i*310
    d.text((x,56),phrase,font=font,fill="#e6edf9")
    for j,n in enumerate((1,peak)):
        y=85+j*215
        panels.paste(plate(isolate(layer,n),(586,173,981,434),(296,196)),(x,y))
        d.text((x+10,y+166),f"第 {n} 帧",font=font,fill="#e8efff",stroke_width=2,stroke_fill="#263243")
panels.save(root/f"{mode}_skirt_layers_v007.png",optimize=True)
if not args.draft:
    preview=[plate(im,(467,58,1405,919),(630,578)) for im in frames[:12]]
    preview[0].save(root/"rear_fire_skirt_v007.webp",save_all=True,append_images=preview[1:],
                    duration=[42,42,41]*4,loop=0,quality=87,method=5)
