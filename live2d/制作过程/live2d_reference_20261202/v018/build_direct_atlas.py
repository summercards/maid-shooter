from pathlib import Path
from copy import deepcopy
import hashlib
import json
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

root = Path(__file__).resolve().parent
assets = Path(r"I:/工作项目/shellstrom2/ShellStorm2")/"art_source/characters/live2d_reference_study"
old_file = assets/"live2d_reference_atlas_v017.png"
parts = assets/"skirt_parts_v017"
png = root/"live2d_reference_atlas_v018.png"
receipt = root/"live2d_reference_atlas_v018.json"
previous = json.loads((root.parent/"v017/live2d_reference_atlas_v017.json").read_text("utf8"))
atlas = Image.open(old_file).convert("RGBA")
assert atlas.size == tuple(previous["size"]) == (1024, 1024)
ids = {
    "skirt_front": "red_front.png",
    "skirt_back": "red_back.png",
    "skirt_lace": "white_front.png",
    "skirt_lace_back": "white_back.png",
}
def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

assert sha(old_file) == previous["atlas_sha256"]
layout = deepcopy(previous)
layout["base_atlas_sha256"] = previous["atlas_sha256"]
layout["direct_replacements"] = list(ids)
layout["art_method"] = "Uniform contain-resize of independently split attachment RGBA, original atlas allocations maintained."
layout["replacement_projection"] = "[x_atlas,y_atlas] = rect[:2] + ([x_native,y_native] - source_sample_box[:2]) * uniform_scale"
layout["version"] = "v018"
guard = layout["guard_each_px"]
before = np.asarray(atlas).copy()
changed = np.zeros(before.shape[:2], bool)
notes = {}
panels = []

for key, name in ids.items():
    path = parts/name
    original = Image.open(path).convert("RGBA")
    alpha_bounds = original.getchannel("A").getbbox()
    assert alpha_bounds and tuple(original.size) == (1447, 1087), (name,original.size)
    x0, y0, x1, y1 = (alpha_bounds[0]-6, alpha_bounds[1]-6, alpha_bounds[2]+6, alpha_bounds[3]+6)

    row = layout["rectangles"][key]
    l, t, r, b = row["allocation"]
    a, c, d, e = row["rect"]
    iw, ih = d-a, e-c
    assert (l+guard, t+guard, r-guard, b-guard) == (a,c,d,e)
    source_width, source_height = x1-x0, y1-y0
    k = min(iw/source_width, ih/source_height)
    tw = min(iw, math.ceil(source_width*k-1e-9))
    th = min(ih, math.ceil(source_height*k-1e-9))
    ideal_width, ideal_height = tw/k, th/k
    center_x, center_y = (x0+x1)/2, (y0+y1)/2
    sample = (
        center_x-ideal_width/2, center_y-ideal_height/2,
        center_x+ideal_width/2, center_y+ideal_height/2,
    )
    # Pillow's premultiplied Lanczos sampling uses the same transform on
    # both axes. Padding covers any fractional sampling interval outside
    # the original plate without introducing pixels.
    margin = 24
    add = Image.new("RGBA",(original.width+2*margin, original.height+2*margin))
    add.paste(original,(margin,margin))
    resized = add.resize((tw,th),Image.Resampling.LANCZOS,box=tuple(n+margin for n in sample))
    x, y = a+(iw-tw)//2, c+(ih-th)//2
    rectangular_sprite = np.zeros((b-t,r-l,4),np.uint8)
    sub = rectangular_sprite[y-t:y-t+th,x-l:x-l+tw]
    sub[:] = np.asarray(resized)
    mask = rectangular_sprite[:,:,3]
    dist, near = ndimage.distance_transform_edt(mask<128,return_indices=True)
    bleed = (mask==0)&(dist<=5)
    rectangular_sprite[bleed,:3] = rectangular_sprite[near[0,bleed],near[1,bleed],:3]
    assert not any(m.any() for m in (mask[:guard],mask[-guard:],mask[:,:guard],mask[:,-guard:]))
    assert np.array_equal(sub[:,:,3],np.asarray(resized)[:,:,3])
    atlas.paste(Image.fromarray(rectangular_sprite),(l,t))
    changed[t:b,l:r] = True

    old_rect = row["rect"]
    row.update(
        rect=[x,y,x+tw,y+th],
        v017_rect=old_rect,
        source_file=str(path.relative_to(assets)).replace(chr(92),"/"),
        source_bbox=[x0,y0,x1,y1],
        source_alpha_bbox=list(alpha_bounds),
        source_sample_box=list(sample),
        expanded_box=list(sample),
        original_wh=list(original.size),
        resampled_native_wh=[tw,th],
        uniform_scale=k,
        source_sha256=sha(path),
        clockwise=False,
        replacement="direct_rgba_uniform_scale",
    )
    notes[key] = {
        "source_bbox":row["source_bbox"], "source_sample_box":row["source_sample_box"],
        "rect":row["rect"], "allocation":row["allocation"], "uniform_scale":k,
        "alpha_pixels_at_least_128":int((mask>=128).sum()),
        "alpha_components_at_least_128":int(ndimage.label(mask>=128)[1]),
        "alpha_diff_pixels_from_v017":int(np.count_nonzero(mask!=before[t:b,l:r,3])),
    }
    assert notes[key]["alpha_components_at_least_128"] == 1
    panels.append((key, original.crop((x0,y0,x1,y1)), resized))

after = np.asarray(atlas)
assert np.array_equal(after[~changed],before[~changed])
outside = int(np.count_nonzero(~changed))
atlas.save(png,optimize=True)
layout["atlas_sha256"] = sha(png)
layout["replacement_checks"] = {"unchanged_pixels_outside_4_allocations":outside,"guard_verified":True,"tiles":notes}
receipt.write_text(json.dumps(layout,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def board(size):
    base = Image.new("RGB",size,"#283544")
    draw = ImageDraw.Draw(base)
    for iy in range(0,size[1],19):
        for ix in range(0,size[0],19):
            if (ix//19 + iy//19)%2:
                draw.rectangle((ix,iy,ix+18,iy+18),fill="#354457")
    return base

preview = board(atlas.size)
preview.paste(atlas,(0,0),atlas)
preview.save(root/"atlas_preview_v018.png",optimize=True)
summary = Image.new("RGB",(1404,575),"#17212f")
d = ImageDraw.Draw(summary)
headline = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",29)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
d.text((15,11),"附件拆分与 1024 图集直入",font=headline,fill="white")
cn = {"skirt_front":"酒红外裙前片","skirt_back":"酒红外裙后片",
      "skirt_lace":"白衬裙前片","skirt_lace_back":"白衬裙后片"}
for j,(key,src,tex) in enumerate(panels):
    left = 15+j*348
    for i,(flag,art) in enumerate((("拆分原稿",src),("图集 RGBA",tex))):
        y = 59+i*252
        d.text((left,y),cn[key]+" · "+flag,font=font,fill="#e1eaf7")
        tile = board((332,206))
        im = art.copy()
        im.thumbnail((tile.width-12,tile.height-12),Image.Resampling.LANCZOS)
        if i == 1:
            ratio=min((tile.width-12)/art.width,(tile.height-12)/art.height)
            im=art.resize((max(1,round(art.width*ratio)),max(1,round(art.height*ratio))),Image.Resampling.LANCZOS)
        tile.paste(im,((tile.width-im.width)//2,(tile.height-im.height)//2),im)
        summary.paste(tile,(left,y+30))
summary.save(root/"direct_atlas_panels_v018.png",optimize=True)
print(json.dumps({"atlas_sha256":layout["atlas_sha256"],"unchanged_outside_allocations":outside,"tiles":notes},ensure_ascii=False))

