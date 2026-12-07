from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
import numpy as np
r=root/"renders"
old=root.parent/"v010/final_renders"
def read(path):
    return Image.open(path).convert("RGBA")
def frame(n):return read(r/f"frame_{n:02}.png")
def panel(image,box,size):
    p=Image.new("RGBA",size,"#354153")
    p.alpha_composite(image.crop(box).resize(size,Image.Resampling.LANCZOS))
    return p.convert("RGB")
start=np.asarray(frame(1))
first=np.asarray(read(old/"frame_01.png"))
loop=np.array_equal(np.asarray(frame(13)),start)
pixel_diffs=[]
silhouette_errors=[]
for n in range(1,14):
    a=np.asarray(frame(n)); b=np.asarray(read(old/f"frame_{n:02}.png"))
    dif=np.any(a!=b,axis=2)
    y,x=np.nonzero(dif)
    assert y.size>100
    assert x.min()>625 and x.max()<960 and y.min()>183 and y.max()<383, (n,x.min(),y.min(),x.max(),y.max())
    silhouette_errors.append(int(np.count_nonzero((a[:,:,3]>128)!=(b[:,:,3]>128))))
    pixel_diffs.append(len(y))
assert loop
L=np.asarray(read(r/"left_only.png"))[:,:,3]>=100
R=np.asarray(read(r/"right_only.png"))[:,:,3]>=100
whole=np.asarray(read(r/"pelvis_06.png"))[:,:,3]>=100
g0=np.asarray(read(r/"leg_left_06.png"))[:,:,3]>=125
g1=np.asarray(read(r/"leg_right_06.png"))[:,:,3]>=125
cover=ndimage.binary_closing(whole,iterations=2)
_,components=ndimage.label(cover)
seam=(L&R)
assert min(L.sum(),R.sum())>2000 and seam.sum()>40
assert components==1
def contact(patch, leg, side):
    start=ndimage.binary_erosion(patch,iterations=1)
    edge=patch&~start
    if side=="left":
        yy,xx=np.ogrid[:941,:1672]
        lower=(xx<777)&(yy>253)&(yy<327)
    else:
        yy,xx=np.ogrid[:941,:1672]
        lower=(xx>787)&(xx<910)&(yy>287)&(yy<335)
    edge&=lower
    dd=ndimage.distance_transform_edt(~leg)
    mask=edge&(dd<=3)
    return int(edge.sum()),int(mask.sum())
touch=[contact(L,g0,"left"),contact(R,g1,"right")]
proof={"exact_mesh_footprints":bool(not np.any((start[:,:,3]>128)!=(first[:,:,3]>128))),
       "retained_loop_pixel_exact":bool(loop),"source_overlapping_pixels_f6":int(seam.sum()),
       "left_pixels_f6":int(L.sum()),"right_pixels_f6":int(R.sum()),"joined_fabric_components_f6":components,
       "leg_edge_contact_f6":touch,"pixel_diffs_v010":pixel_diffs,"silhouette_errors":silhouette_errors}
(root/"appearance_v011.json").write_text(json.dumps(proof,indent=2),encoding="utf8")
print(json.dumps(proof))

fonts=Path("C:/Windows/Fonts")
title=ImageFont.truetype(str(fonts/"msyhbd.ttc"),27)
label=ImageFont.truetype(str(fonts/"msyh.ttc"),18)
board=Image.new("RGB",(1166,659),"#16212e")
draw=ImageDraw.Draw(board)
draw.text((20,13),"原画补齐与左右分层 · Blender 实渲",font=title,fill="#edf3fc")
for i,(path,desc) in enumerate(((old/"frame_06.png","v010 · 提摆"),(r/"frame_01.png","v011 · 起势"),
                               (r/"frame_06.png","v011 · 提摆"))):
    x=20+i*380
    draw.text((x,58),desc,font=label,fill="#e3eaf6")
    board.paste(panel(read(path),(633,175,986,444),(366,279)),(x,87))
for i,(path,desc) in enumerate(((r/"left_only.png","左胯单层"),(r/"right_only.png","右胯单层"),
                               (r/"pelvis_06.png","左右合成"))):
    x=20+i*380
    draw.text((x,401),desc,font=label,fill="#e3eaf6")
    board.paste(panel(read(path),(644,188,974,387),(366,221)),(x,430))
board.save(root/"hip_redraw_review_v011.png",optimize=True)
loopimg=[panel(frame(n),(472,58,1410,923),(635,586)) for n in range(1,13)]
loopimg[0].save(root/"rear_hip_v011.webp",save_all=True,append_images=loopimg[1:],
               loop=0,duration=[42,42,41]*4,quality=88,method=5)

