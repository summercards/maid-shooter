"""Make review media directly from the saved Blender frame renders."""
import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.parent/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
import numpy as np

def frame(number):
    with Image.open(root/f"sequence/frame_{number:02}.png") as image:
        return image.convert("RGBA")
def plate(image,bounds,size,color="#343c48"):
    result=Image.new("RGBA",size,color)
    result.alpha_composite(image.crop(bounds).resize(size,Image.Resampling.LANCZOS))
    return result.convert("RGB")

frames=[frame(n) for n in range(1,14)]
rest=np.asarray(frames[0])
last=np.asarray(frames[12])
shoe_boxes=((487,861,597,904),(1067,870,1165,904))
peak = np.asarray(frames[2])
# Alpha just outside the resting model proves visible flash in native pixels.
edges = (slice(155,330),slice(1303,1419))
flash_pix=int(np.count_nonzero((peak[edges][:,:,3] >= 45)&(rest[edges][:,:,3]<4)))
stable=[max(int(np.count_nonzero(np.any(np.asarray(img)[y0:y1,x0:x1] != rest[y0:y1,x0:x1],axis=2)))
            for img in frames) for x0,y0,x1,y1 in shoe_boxes]
checks={"first_and_duplicate_frame_equal":bool(np.array_equal(rest,last)),
        "sole_crop_changed_pixels":stable,"peak_new_alpha_pixels_at_right_of_prop":flash_pix}
assert checks["first_and_duplicate_frame_equal"] and stable == [0,0] and flash_pix>100,checks
(root/"rendered_loop_checks_v005.json").write_text(json.dumps(checks,indent=2),encoding="utf8")
print(checks)

size=(640,300)
board=Image.new("RGB",(1348,719),"#242936")
drawing=ImageDraw.Draw(board)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
for i,(n,title) in enumerate(((1,"第 1 帧 · 预备"),(3,"第 3 帧 · 闪光和后坐"),(5,"第 5 帧 · 外裙展开"),(7,"第 7 帧 · 衬裙与胸部回弹"))):
    x=24+(i%2)*662
    y=53+(i//2)*350
    drawing.text((x,y-35),title,font=font,fill="#eef4ff")
    board.paste(plate(frames[n-1],(565,47,1415,447),size),(x,y))
board.save(root/"rear_fire_phases_v005.png",optimize=True)

animation=[plate(img,(470,55,1414,920),(660,606)) for img in frames[:12]]
animation[0].save(root/"rear_fire_loop_v005.webp", save_all=True, append_images=animation[1:],
                  duration=[42,42,41]*4,loop=0,quality=88,method=5)

