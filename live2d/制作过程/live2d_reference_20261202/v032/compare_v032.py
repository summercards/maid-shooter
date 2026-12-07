from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'_pydeps'))
import numpy as np

o=Path(__file__).resolve().parent
before=o/"before"
after=o/"renders"
a,b=[json.loads((o/f"qa_v0{v}.json").read_text("utf-8")) for v in (29,32)]
assert a["body_static"]==b["body_static"], [k for k in a["body_static"] if a["body_static"][k]!=b["body_static"][k]]
assert a["body_pose_hashes"]==b["body_pose_hashes"]
assert a["atlas_sha256"]==b["atlas_sha256"]
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def render_at(path,i,label="frame"):
    source=Image.open(path/f"{label}_{i:02d}.png").convert("RGBA")
    background=Image.new("RGBA",source.size,(60,62,65,255))
    background.alpha_composite(source)
    return background.convert("RGB")
def make_grid(name,entries,columns,box,magnification=1.55):
    width=int((box[2]-box[0])*magnification)
    height=int((box[3]-box[1])*magnification)
    step_x=width+14;step_y=height+43
    board=Image.new("RGB",(columns*step_x+14,((len(entries)+columns-1)//columns)*step_y+12),(27,31,38))
    draw=ImageDraw.Draw(board)
    for index,(caption,base) in enumerate(entries):
        j,k=index%columns,index//columns
        x,y=j*step_x+14,k*step_y+12
        board.paste(base.crop(box).resize((width,height),Image.Resampling.BICUBIC),(x,y))
        draw.text((x,y+height+5),caption,font=font,fill=(222,226,234))
    board.save(o/name,optimize=True)
box=(890,30,1190,282)
make_grid("V032_头部逐帧验收.png",[(f"第 {i:02d} 帧",render_at(after,i)) for i in range(1,14)],4,box,1.35)
make_grid("V032_替换前后对照.png",[(f"{v} · 第 {i:02d} 帧",render_at(p,i))
          for i in (1,6) for v,p in (("V029",before),("V032",after))],2,box,1.85)
diff=[]
for f in range(1,14):
    old=np.asarray(render_at(before,f),np.int16)
    new=np.asarray(render_at(after,f),np.int16)
    coords=np.argwhere(np.abs(new-old).max(axis=2)>2)
    y0,x0=coords.min(axis=0)
    y1,x1=coords.max(axis=0)
    diff.append([f,int(x0),int(y0),int(x1),int(y1),len(coords)])
loop=np.abs(np.asarray(render_at(after,1),np.int16)-np.asarray(render_at(after,13),np.int16))
crop=loop[box[1]:box[3],box[0]:box[2],:]
print(json.dumps({"matched_body_object_count":len(a["body_static"]),"subframes":b["sampled_poses"],"area_ranges":b["area_ranges"],
                  "camera_depth_margin":b["depth_margin"],"head_loop_max_channel_difference":int(crop.max()),
                  "before_after_regions":diff},ensure_ascii=False))
