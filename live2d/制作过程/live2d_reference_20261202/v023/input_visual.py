from pathlib import Path
from PIL import Image, ImageDraw
import json
base=Path(r"I:/工作项目/女仆射击/live2d")
w=base/"制作过程/live2d_reference_20261202"
o=w/"v023"
file=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-1c4972ae-3fd2-41e0-a5e3-aa8db9ed8f91.png")
atlas=Image.open(base/"live2d_reference_atlas_v018.png").convert("RGBA")
lookup=json.loads((w/"v018/live2d_reference_atlas_v018.json").read_text("utf-8-sig"))
scene=json.loads((o/"scene_info.json").read_text("utf-8"))
print(lookup.keys())
setname=["skirt_lace_back","skirt_lace","skirt_back","skirt_front","leg_left","leg_right","pelvis"]
for k in setname:
    x=scene["parts"][k]
    points=[u for f in x["loop_uv"] for u in f]
    b=[int(min(z[0] for z in points)*1024),int((1-max(z[1] for z in points))*1024),
       int(max(z[0] for z in points)*1024+1),int((1-min(z[1] for z in points))*1024+1)]
    print(k,len(x["xy"]), x["depth"], b, x["materials"])
    im=atlas.crop(b)
    im.save(o/(k+"_atlas.png"))
im1=Image.open(file)
im2=Image.open(base/"skirt_parts_v017/white_back.png")
print("Ref", im1.mode,im1.size,im1.convert("RGBA").getpixel((0,0)),im1.getbbox())
print("Original white_back",im2.mode,im2.size,im2.getbbox())
c=Image.new("RGB",(1350,600),(61,63,67))
for i,(name,im) in enumerate([("v022 frame 01",Image.open(w/"v022/renders_v022/frame_01.png").crop((600,145,1010,440))),
("v022 frame 06",Image.open(w/"v022/renders_v022/frame_06.png").crop((600,145,1010,440))),
("v022 frame 09",Image.open(w/"v022/renders_v022/frame_09.png").crop((600,145,1010,440))),
("Figure 3",im1),("white_back.png",im2),("v022 atlas rear",Image.open(o/"skirt_lace_back_atlas.png"))]):
    x=(i%3)*450+10;y=i//3*300+19
    im=im.convert("RGBA")
    im.thumbnail((423,270))
    c.paste(im,(x,y),im)
    ImageDraw.Draw(c).text((x,y+268),name,fill="#eeeeee")
c.save(o/"input_contact.jpg",quality=93)

