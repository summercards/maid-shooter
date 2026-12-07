from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
import numpy as np
r=root/"renders"
old=root.parent/"v011/renders"
def read(path):return Image.open(path).convert("RGBA")
def arr(path):return np.asarray(read(path))
def boxed(im,box,size):
    bg=Image.new("RGBA",size,"#374659")
    bg.alpha_composite(im.crop(box).resize(size,Image.Resampling.LANCZOS))
    return bg.convert("RGB")
patch=(609,184,967,425)
a=arr(r/"frame_01.png")
z=arr(r/"frame_13.png")
assert np.array_equal(a,z)
changed_silhouette=[]
new_green=[]
changed_extents=[]
for f in range(1,14):
    current=arr(r/f"frame_{f:02}.png")
    baseline=arr(old/f"frame_{f:02}.png")
    changed=np.any(current!=baseline,axis=2)
    yy,xx=np.nonzero(changed)
    assert yy.size and xx.min()>622 and xx.max()<973 and yy.min()>181 and yy.max()<421
    changed_silhouette.append(int(np.count_nonzero((current[:,:,3]>=128)!=(baseline[:,:,3]>=128))))
    def green_spill(im):
        red,gre,blu,opacity=im[215:422,625:974].astype(np.int16).transpose(2,0,1)
        return (opacity>=135)&(gre-np.maximum(red,blu)>=19)
    new_green.append(int(np.count_nonzero(green_spill(current)&~green_spill(baseline))))
    changed_extents.append([int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())])
assert sum(new_green)==0,new_green
L=arr(r/"left_only.png")[:,:,3]>=110
R=arr(r/"right_only.png")[:,:,3]>=110
S=arr(r/"pelvis_06.png")[:,:,3]>=110
assert all(ndimage.label(ndimage.binary_closing(z,iterations=1))[1]==1 for z in (L,R,S))
assert min(L.sum(),R.sum())>2500 and np.count_nonzero(L&R)>40
part=arr(r/"join_under_skirts_06.png")
lc=arr(r/"leg_left_06.png")[:,:,3]>=130
rc=arr(r/"leg_right_06.png")[:,:,3]>=130
def edges(S,leg,box):
    x0,y0,x1,y1=box
    outline=S^ndimage.binary_erosion(S)
    area=outline[y0:y1,x0:x1]
    distance=ndimage.distance_transform_edt(~leg)[y0:y1,x0:x1]
    return [int(np.count_nonzero(area)),int(np.count_nonzero(area&(distance<=3)))]
contacts=[edges(L,lc,(696,253,783,326)),edges(R,rc,(785,248,918,325))]
assert min(x[1] for x in contacts)>=22
report={"rgba_cycle_closes":True,"new_outline_alpha_deltas":changed_silhouette,
        "rgb_change_bounds_by_frame":changed_extents,"left_and_right_connected":True,
        "single_rendered_garment":True,"new_visible_green_spill_pixels":new_green,"left_visible_pixels":int(L.sum()),"right_visible_pixels":int(R.sum()),
        "f6_thigh_contact":[{"edge_samples":a,"within_3_px":b} for a,b in contacts]}
(root/"appearance_v012.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))
font_path=Path("C:/Windows/Fonts")
big=ImageFont.truetype(str(font_path/"msyhbd.ttc"),26)
label=ImageFont.truetype(str(font_path/"msyh.ttc"),18)
board=Image.new("RGB",(1154,317),"#172230")
d=ImageDraw.Draw(board)
d.text((17,12),"附件直拆后的 Blender 贴合验收",font=big,fill="#edf3fc")
for i,(name,text) in enumerate((("frame_01","起势 · 原结构"),("join_under_skirts_06","第 6 帧 · 裙下接边检查"),
                                ("frame_06","第 6 帧 · 提摆合成"))):
    x=18+i*379
    d.text((x,56),text,font=label,fill="#edf3ff")
    board.paste(boxed(read(r/(name+".png")),patch,(366,233)),(x,77))
board.save(root/"blender_join_review_v012.png",optimize=True)

