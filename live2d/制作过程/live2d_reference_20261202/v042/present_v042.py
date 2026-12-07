from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
a,b=[json.loads((o/f"capture_{n}.json").read_text("utf-8")) for n in ("041","042")]
assert a["shoot"]==b["shoot"] and a["mesh"]==b["mesh"]
allowed={f"{p}|{i}" for p,i in json.loads((o/"改动曲线.json").read_text("utf-8"))}
assert {k for k in a["curves"] if a["curves"][k]!=b["curves"][k]}==allowed
offset=np.array([0,-.105,0])
upper_error=0.
bone_error=0.
feet_error=0.
for p,q in zip(a["samples"],b["samples"]):
    for name,vs in p["upper"].items():
        error=np.linalg.norm(np.asarray(q["upper"][name])-np.asarray(vs)-offset,axis=1)
        upper_error=max(upper_error,float(error.max()*100))
    for name,(pos,axes) in p["bones"].items():
        new_pos,new_axes=q["bones"][name]
        bone_error=max(bone_error,float(np.max(np.abs(new_pos-np.asarray(pos)-offset))*100),
                       float(np.max(np.abs(new_axes-np.asarray(axes)))*100))
    for name,vs in p["feet"].items():
        feet_error=max(feet_error,float(np.linalg.norm(q["feet"][name]-np.asarray(vs),axis=1).max()*100))
assert upper_error<.008 and bone_error<.012 and feet_error<.001,(upper_error,bone_error,feet_error)
ranges={}
for n in a["samples"][0]["ratio"]:
    prev=[x["ratio"][n] for x in a["samples"]]
    next_values=[x["ratio"][n] for x in b["samples"]]
    ranges[n]={"old":[min(prev),max(prev)],"new":[min(next_values),max(next_values)]}
    assert max(next_values)<max(prev) and min(next_values)>.895,ranges
    if n.startswith("thigh"):
        assert max(next_values)<1.044
area=b["min_areas"]
assert min(area.values())>0
note={"samples":149,"translated_upper_body_px":10.5,"upper_body_deviation_after_offset_px":upper_error,
      "shoe_world_pixel_error":feet_error,"leg_lengths_normalized_to_rest":ranges,"min_mesh_area_ratio":min(area.values())}
(o/"V042_验收.json").write_text(json.dumps(note,indent=2),"utf-8")
print(json.dumps(note,ensure_ascii=False))
before=o.parent/"v041/实渲"
after=o/"实渲"
def get(folder,i):return Image.open(folder/f"frame_{i:03d}.png").convert("RGBA")
frames=[get(after,i) for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
def view(f,box,dims):
    fg=f.crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(57,61,68,255));bg.alpha_composite(fg)
    return bg.convert("RGB")
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
w,h=285,307
board=Image.new("RGB",(4*(w+10)+10,2*(h+36)+10),(25,29,34))
d=ImageDraw.Draw(board)
for row,(tag,folder) in enumerate((("V041",before),("V042",after))):
    for j,(f,l) in enumerate(((8,"上抬"),(11,"高点"),(19,"回落"),(28,"伏低"))):
        x,y=10+j*(w+10),10+row*(h+36)
        board.paste(view(get(folder,f),(316,95,772,600),(w,h)),(x,y))
        d.text((x+3,y+h+6),f"{tag} · 第 {f:02d} 帧  {l}",font=font,fill=(233,237,241))
board.save(o/"V042_膝部前后对照.png",optimize=True)
clip=[view(f,(312,12,872,602),(544,573)) for f in frames[:-1]]
delay=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(37)]
clip[0].save(o/"V042_待机循环.webp",save_all=True,append_images=clip[1:],duration=delay,loop=0,method=5,quality=92)
