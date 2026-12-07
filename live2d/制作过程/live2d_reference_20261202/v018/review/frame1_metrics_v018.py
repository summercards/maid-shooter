"""Frame-one endpoint checks in original 1672×941 artwork coordinates."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

root = Path(__file__).resolve().parents[2]
out = Path(__file__).resolve().parent
ref = Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-17f472a7-a16b-4c23-a801-bcdf8fbd6563.png")
guides = json.loads((root/"v017/original_fold_guides.json").read_text("utf8"))
shape = (941, 1672)
raw = np.array(Image.open(ref).convert("RGBA"))
assert raw.shape[:2] == shape
rgb = raw[..., :3].astype(int)
green = (rgb[..., 1] > 115) & (rgb[..., 1] - rgb[..., 0] > 45) & (rgb[..., 1] - rgb[..., 2] > 40)
raw[green, 3] = 0

def every_column(points):
    values = np.full(1672, -1.)
    for (xa,ya), (xb,yb) in zip(points, points[1:]):
        for t in np.linspace(0,1,max(abs(xa-xb)*4,3)+1):
            x = round(xa+(xb-xa)*t)
            values[x] = max(values[x],ya+(yb-ya)*t)
    return values

red = every_column(guides["skirt_front"]["path"])
white = every_column(guides["skirt_lace"]["path"])
xx, yy = np.meshgrid(np.arange(shape[1]), np.arange(shape[0]))
gap_zone = [(784,334),(791,335),(798,344),(806,360),(811,373),(821,387),
            (826,395),(818,398),(801,399),(786,396),(769,391),(774,377),(777,367),(781,351)]
gap = Image.new("L", (shape[1], shape[0]))
ImageDraw.Draw(gap).polygon(gap_zone, fill=255)
gap = np.asarray(gap) >= 128
front_zone = (xx>=697) & (xx<=948) & (red>0) & (white>0) & (yy>=red-1) & (yy<=white+1)

def chroma(p):
    rgb = p[..., :3].astype(float)
    r, g, b = np.moveaxis(rgb, 2, 0)
    a = p[..., 3] >= 128
    lining = a & (r > 133) & (g > .65*r) & (b >= .74*r) & (b >= g-9)
    dark_red = a & (r < 125) & (r > 16) & (r >= 1.16*g) & (b > .91*g)
    return lining, dark_red

white_ref, dark_ref = chroma(raw)
white_target = front_zone & white_ref
dark_target = gap & dark_ref
measure = {}
for label, frame in (
    ("reference", None),
    ("v016", root/"v016/renders_atlas/frame_01.png"),
    ("v017", root/"v017/renders_candidate/frame_01.png"),
    ("candidate", Path(sys.argv[1]) if len(sys.argv)>1 else None),
):
    if label == "candidate" and not frame:
        continue
    img = np.array(Image.open(frame).convert("RGBA")) if frame else raw
    lining, dark_red = chroma(img)
    result = {
        "dark_gap_target_pixels": int(dark_target.sum()),
        "dark_gap_recovered": round(float((dark_target & dark_red).sum()/dark_target.sum()),4),
        "gap_white_like_pixels": int((gap & lining).sum()),
        "front_white_target_pixels": int(white_target.sum()),
        "front_white_recovered_within_3px": round(float((white_target & ndimage.binary_dilation(lining,iterations=3)).sum()/white_target.sum()),4),
        "front_white_recovered_direct": round(float((white_target & lining).sum()/white_target.sum()),4),
        "central_white_recovered_direct": round(float((white_target & lining & (xx<=859)).sum()/(white_target & (xx<=859)).sum()),4),
        "right_drape_white_recovered_direct": round(float((white_target & lining & (xx>=870)).sum()/(white_target & (xx>=870)).sum()),4),
    }
    measure[label] = result
dest = out/"frame1_metrics_v018.json"
dest.write_text(json.dumps(measure,indent=2)+"\n",encoding="utf8")
thumb = Image.fromarray(raw).crop((620,185,975,427)).resize((710,484))
board = Image.new("RGB",thumb.size,"#344253")
board.paste(thumb,(0,0),thumb)
draw = ImageDraw.Draw(board)
def at(v):
    return ((v[0]-620)*2,(v[1]-185)*2)
draw.line([at(p) for p in gap_zone+[gap_zone[0]]],fill="#41fa92",width=2)
draw.line([at(p) for p in guides["skirt_front"]["path"]],fill="#ffcf4f",width=2)
draw.line([at(p) for p in guides["skirt_lace"]["path"]],fill="#52e2ff",width=2)
board.save(out/"frame1_anchors_v018.png",optimize=True)
print(json.dumps(measure,indent=2))

