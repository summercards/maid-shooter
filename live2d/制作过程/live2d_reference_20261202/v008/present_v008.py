"""Native-render checks for the overlap marked in the operator's reference."""
from pathlib import Path
import argparse,json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
import numpy as np

cli=argparse.ArgumentParser()
cli.add_argument("--draft",action="store_true")
args=cli.parse_args()
mode="draft" if args.draft else "final"
before=root.parent/"v007/final_renders"
after=root/f"{mode}_renders"
def image(path):
    with Image.open(path) as im:
        return im.convert("RGBA")
def frame(folder,f):
    return image(folder/f"frame_{f:02}.png")
def alpha(folder,l,f):
    return np.asarray(image(folder/"layers"/f"{l}_{f:02}.png"))[:,:,3]
def changed(a,b,threshold=0):
    return np.max(np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16)),axis=2)>threshold
def area_stats(folder,f):
    window=(slice(260,329),slice(590,675))
    front=alpha(folder,"skirt_lace",f)>=100
    rev=alpha(folder,"skirt_back",f)>=100
    trim=alpha(folder,"skirt_front",f)>=130
    front_far=front&~trim
    beyond=ndimage.distance_transform_edt(~rev)
    area=front_far[window]
    main=np.nonzero(area)
    return {
        "pale_tip_visible_pixels":int(area.sum()),
        "pale_unsupported_pixels":int(np.count_nonzero((front_far&(beyond>2.5))[window])),
        "leftmost_pale_tip_x":int(590+main[1].min()) if main[1].size else None,
    }

first_v7=frame(before,1)
first=frame(after,1)
poses=(5,6,7,9)
a={str(f):area_stats(before,f) for f in poses}
b={str(f):area_stats(after,f) for f in poses}
report={"first_vs_v007_changed_px":int(changed(first_v7,first).sum()),
        "first_vs_v007_gt_8_px":int(changed(first_v7,first,8).sum()),
        "first_and_loop_seam_equal":not np.any(changed(first,frame(after,13))),
        "before_front_fringe":a,"after_front_fringe":b,
        "rear_cover":{}}
for variant,path in (("before",before),("after",after)):
    for f in (1,6):
        without=path/"layers"/f"no_lace_back_{f:02}.png"
        roi=(slice(224,348),slice(596,716))
        visible=changed(frame(path,f),image(without),19)[roi]
        closed=ndimage.binary_closing(visible,iterations=2)
        labels,count=ndimage.label(closed)
        areas=np.bincount(labels[closed],minlength=count+1)
        report["rear_cover"][variant+str(f)]={
            "in_frame_behind_fringe_px":int(visible.sum()),
            "largest_connected_reveal_px":int(max(areas,default=0))}
assert report["first_and_loop_seam_equal"]
for f in (4,5,6,7,9,11):
    measured=changed(first,frame(after,f))
    assert all(not np.any(measured[y0:y1,x0:x1]) for x0,y0,x1,y1 in
               ((487,861,597,904),(1067,870,1165,904)))
if not args.draft:
    assert report["first_vs_v007_gt_8_px"]<1000
    assert report["rear_cover"]["after6"]["in_frame_behind_fringe_px"]>report["rear_cover"]["before6"]["in_frame_behind_fringe_px"]
    assert b["6"]["leftmost_pale_tip_x"]>=a["6"]["leftmost_pale_tip_x"]+9

(root/f"{mode}_roll_validation_v008.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))

def panel(source,box,size):
    base=Image.new("RGBA",size,"#354153")
    base.alpha_composite(source.crop(box).resize(size,Image.Resampling.LANCZOS))
    return base.convert("RGB")

fonts=Path("C:/Windows/Fonts")
title=ImageFont.truetype(str(fonts/"msyhbd.ttc"),28)
font=ImageFont.truetype(str(fonts/"msyh.ttc"),19)
textcolor="#eef4ff"
board=Image.new("RGB",(1273,639),"#17202d")
draw=ImageDraw.Draw(board)
draw.text((23,15),"红圈区域 · 后裙回卷实渲验收",font=title,fill=textcolor)
box=(592,163,960,415)
size=(395,270)
for i,(folder,tag) in enumerate(((before,"v007"),(after,"v008"))):
    y=64+i*284
    for j,(f,caption) in enumerate(((5,"外裙扬起"),(6,"后衬翻面"),(7,"回收过渡"))):
        x=23+j*413
        draw.text((x,y),f"{tag} · 第 {f} 帧 {caption}",font=font,fill=textcolor)
        board.paste(panel(frame(folder,f),box,(395,255)),(x,y+24))
board.save(root/f"{mode}_fold_review_v008.png",optimize=True)

if not args.draft:
    preview=[panel(frame(after,n),(470,57,1418,920),(633,577)) for n in range(1,13)]
    preview[0].save(root/"rear_fire_v008.webp",save_all=True,append_images=preview[1:],
                    duration=[42,42,41]*4,loop=0,quality=89,method=5)
