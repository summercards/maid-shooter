from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import scipy.ndimage as ndi
previous=root.parent/"v012/renders"
after=root/"final_renders"
before_solo=root/"probe"
after_solo=after/"layers"
def load(p):
    return Image.open(p).convert("RGBA")
def frame(folder,n):return load(folder/f"frame_{n:02}.png")
def panel(im,box,size):
    w=Image.new("RGBA",size,"#3b4657")
    w.alpha_composite(im.crop(box).resize(size,Image.Resampling.LANCZOS))
    return w.convert("RGB")
def alpha(folder,name,n):
    return np.array(load(folder/f"{name}_{n:02}.png"))[:,:,3]
def centre_lift(name):
    a=alpha(before_solo,name,6)
    b=alpha(after_solo,name,6)
    d=[]
    for x in range(712,878,4):
        ya=np.flatnonzero(a[:,x]>=130)
        yb=np.flatnonzero(b[:,x]>=130)
        if len(ya) and len(yb):d.append(int(ya[-1])-int(yb[-1]))
    return {"median_up_px":float(np.median(d)),"count":len(d),"upper_percentile":float(np.percentile(d,90))}
def right_edge(name,n=2,range_y=(387,435)):
    old=alpha(before_solo,name,n)
    new=alpha(after_solo,name,n)
    shifts=[]
    for y in range(*range_y):
        x0=np.flatnonzero(old[y,890:1002]>=128)
        x1=np.flatnonzero(new[y,890:1002]>=128)
        if len(x0) and len(x1):
            shifts.append(int(x0[-1])-int(x1[-1]))
    return {"p95_retracted_px":float(np.percentile(shifts,95)),"median_retracted_px":float(np.median(shifts)),
            "rows":len(shifts)}
a=np.asarray(frame(after,1))
b=np.asarray(frame(after,13))
same=bool(np.array_equal(a,b))
assert same
feet=[]
for box in ((487,861,597,904),(1067,870,1165,904)):
    x0,y0,x1,y1=box
    feet.append(max(int(np.count_nonzero(np.any(np.asarray(frame(after,f))[y0:y1,x0:x1]!=a[y0:y1,x0:x1],axis=2))) for f in range(1,14)))
assert feet==[0,0]
report={"rgba_loop_matches":same,"stance_pixels_changed":feet,
        "central_hem_lift_f6":{"red":centre_lift("skirt_front"),"ivory":centre_lift("skirt_lace")},
        "isolated_right_edge_f2":{"thigh":right_edge("leg_right"),"red_tail":right_edge("skirt_front",range_y=(373,419))}}
print(json.dumps(report))
assert report["central_hem_lift_f6"]["red"]["median_up_px"]>=4
assert report["central_hem_lift_f6"]["ivory"]["median_up_px"]>=3
assert report["isolated_right_edge_f2"]["thigh"]["p95_retracted_px"]>=8

(root/"appearance_v013.json").write_text(json.dumps(report,indent=2),encoding="utf8")
fonts=Path("C:/Windows/Fonts")
big=ImageFont.truetype(str(fonts/"msyhbd.ttc"),28)
label=ImageFont.truetype(str(fonts/"msyh.ttc"),18)
board=Image.new("RGB",(1208,639),"#17222f")
d=ImageDraw.Draw(board)
d.text((20,12),"裙摆提起、右腿贴合和上衣回弹 · Blender 实渲",font=big,fill="#f0f4fc")
tests=[(2,"第 2 帧 · 右腿与裙尖",(861,317,1000,454),(321,260)),
       (6,"第 6 帧 · 前后裙层提摆",(596,169,988,451),(363,260)),
       (8,"第 8 帧 · 上衣回弹",(918,177,1102,364),(260,259))]
for i,(folder,tag) in enumerate(((previous,"v012"),(after,"v013"))):
    y=73+i*282
    for j,(n,caption,box,size) in enumerate(tests):
        x=18+j*395
        d.text((x,y),f"{tag} · {caption}",font=label,fill="#edf3fb")
        board.paste(panel(frame(folder,n),box,size),(x,y+24))
crop=(472,59,1415,923)
views=[panel(frame(after,n),crop,(635,582)) for n in range(1,13)]
views[0].save(root/"rear_sway_v013.webp",save_all=True,append_images=views[1:],
              loop=0,duration=[42,42,41]*4,quality=89,method=5)
board.save(root/"motion_review_v013.png",optimize=True)
