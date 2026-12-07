from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2,numpy as np
a,b=[json.loads((loc/"qa_37.json").read_text("utf-8")) for loc in (o.parent/"v038",o)]
assert a["shoot_digest"]==b["shoot_digest"]
assert not b["flips"] and b["shoe_delta_px"]==0 and b["loop_delta_px"]==0
m=json.loads((o/"动作量化验收.json").read_text("utf-8"))
assert m["right_hem_rise_along_thigh_px"]>5 and m["rear_rise_px"]>7
assert m["bent_frame"]<m["skirt_peak_frame"]<m["bent_frame"]+4
assert m["legs"]["right"]["bend"][1]-m["legs"]["right"]["bend"][0] < .65*(m["legs"]["left"]["bend"][1]-m["legs"]["left"]["bend"][0])
folder=o/"实渲"
frames=[Image.open(folder/f"frame_{i:03d}.png").convert("RGBA") for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
foot_start=int(855*.66)
foot=np.asarray(frames[0])[foot_start:]
assert all(np.array_equal(foot,np.asarray(f)[foot_start:]) for f in frames)
def view(frame,box,dims):
    im=frame.convert("RGBA").crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(57,61,68,255))
    bg.alpha_composite(im)
    return bg.convert("RGB")
clip=[view(f,(308,12,879,603),(558,577)) for f in frames[:-1]]
dur=[round(1000*(j+1)/24)-round(1000*j/24) for j in range(37)]
clip[0].save(o/"V039_待机屈膝与裙摆.webp",save_all=True,append_images=clip[1:],duration=dur,loop=0,quality=92,method=5)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",16)
w,h=337,326
board=Image.new("RGB",(3*(w+12)+12,2*(h+40)+12),(26,29,35))
draw=ImageDraw.Draw(board)
video=cv2.VideoCapture(r"C:/Users/zhuangmenghong/Desktop/exp_4v10a_00004-audio.mp4")
for idx,(f,ref,comment) in enumerate(((12,27,"伸腿、落裙"),(30,43,"屈膝、后胯抬起"),(32,45,"裙摆抬到高点"))):
    x=12+idx*(w+12)
    video.set(cv2.CAP_PROP_POS_FRAMES,ref)
    ok,raw=video.read()
    assert ok
    im=Image.fromarray(cv2.cvtColor(raw,cv2.COLOR_BGR2RGB))
    board.paste(view(im,(211,8,696,470),(w,h)),(x,10))
    draw.text((x+3,h+15),f"参考  {ref/24:.2f} 秒 · {comment}",font=font,fill="white")
    board.paste(view(frames[f-1],(307,15,878,602),(w,h)),(x,h+50))
    draw.text((x+3,2*h+55),f"V039 第 {f:02d} 帧 · {comment}",font=font,fill="white")
video.release()
board.save(o/"V039_参考动作与裙摆对照.png",optimize=True)

w,h=300,224
grid=Image.new("RGB",(4*(w+10)+10,3*(h+32)+10),(27,30,36))
draw=ImageDraw.Draw(grid)
for i,f in enumerate((1,5,8,12,16,19,23,27,30,32,35,38)):
    x,y=10+i%4*(w+10),10+i//4*(h+32)
    grid.paste(view(frames[f-1],(390,99,713,340),(w,h)),(x,y))
    draw.text((x+2,y+h+5),f"第 {f:02} 帧",font=small,fill="white")
grid.save(o/"V039_裙腿接缝验收.png",optimize=True)
print("shooting unaffected, 38 render frames, planted shoes, loop sealed, right hem lifts along the thigh")
