import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
data=json.loads((out/"待机数值验收.json").read_text("utf-8"))
shoot_v035=(out/"shoot_v035.json").read_bytes()
shoot_v036=(out/"shoot_v036.json").read_bytes()
assert shoot_v035==shoot_v036
files=out/"待机实渲"
frames=[Image.open(files/f"frame_{i:03d}.png").convert("RGBA") for i in range(1,98)]
first,last=[np.asarray(x,np.int16) for x in (frames[0],frames[-1])]
difference=np.max(np.abs(first-last))
assert difference==0
base=np.asarray(frames[0],np.int16)
feet_slice=np.s_[int(840*.7):,:,:]
foot_delta=max(np.max(np.abs(base[feet_slice]-np.asarray(f,np.int16)[feet_slice])) for f in frames)
print("support crop max delta:",int(foot_delta)); assert foot_delta<=1
assert np.max(np.abs(base-np.asarray(frames[37],np.int16)))>100
report={"idle_loop_max_pixel_difference":int(difference),"soles_max_pixel_difference":int(foot_delta),
        "native_frames":len(frames),"source_shoot_action_and_geometry_equal":True}
(out/"待机像素验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(report,ensure_ascii=False))
def preview(src,region,dims):
    a=src.crop(region).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(64,67,73,255))
    bg.alpha_composite(a)
    return bg.convert("RGB")
crop=(325,34,925,643)
anim=[preview(frame,crop,(540,548)) for frame in frames[:-1]]
duration=[round((i+1)*1000/24)-round(i*1000/24) for i in range(96)]
anim[0].save(out/"V036_待机呼吸循环.webp",save_all=True,append_images=anim[1:],duration=duration,
             loop=0,quality=90,method=4)
mini=(424,40,912,320)
board=Image.new("RGB",(1444,912),(30,34,41))
f=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
d=ImageDraw.Draw(board)
phases=[(1,"起始"),(20,"吸气"),(38,"吸气高点"),(71,"呼气回落")]
for c,(i,label) in enumerate(phases):
    x=12+c*360
    img=preview(frames[i-1],crop,(346,351))
    board.paste(img,(x,11))
    d.text((x,367),f"第 {i:02d} 帧  {label}",font=f,fill=(232,235,239))
for c,(i,label) in enumerate(((1,"起始"),(38,"胸背抬起"),(63,"布料回摆"),(97,"闭合"))):
    x=12+c*360
    img=preview(frames[i-1],mini,(346,199))
    board.paste(img,(x,405))
    d.text((x,613),f"第 {i:02d} 帧  {label}",font=small,fill=(232,235,239))
d.text((12,667),"鞋底局部 · 起始、吸气高点、呼气、闭合",font=f,fill=(232,235,239))
for c,(i,label) in enumerate(((1,"01"),(38,"38"),(71,"71"),(97,"97"))):
    x=12+c*360
    img=preview(frames[i-1],(337,537,821,643),(346,76))
    board.paste(img,(x,706))
    d.text((x,792),f"第 {label} 帧",font=small,fill=(232,235,239))
board.crop((0,0,1444,828)).save(out/"V036_待机关键帧验收.png",optimize=True)
