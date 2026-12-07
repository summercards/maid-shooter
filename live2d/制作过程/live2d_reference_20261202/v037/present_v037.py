from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2,numpy as np
base,new=[json.loads((o/f"qa_{p}.json").read_text("utf-8")) for p in (96,37)]
assert base["shoot_digest"]==new["shoot_digest"] and base["idle_mesh_digest"]==new["idle_mesh_digest"]
assert not new["flips"] and new["shoe_delta_px"]==0
files=o/"实渲"
frames=[Image.open(files/f"frame_{i:03d}.png").convert("RGBA") for i in range(1,39)]
assert frames[0].tobytes()==frames[-1].tobytes()
foot0=np.asarray(frames[0])[int(843*.66):,:,:]
assert max(int(np.max(np.abs(np.asarray(f,dtype=np.int16)[int(843*.66):]-foot0))) for f in frames)==0
movie=cv2.VideoCapture(r"C:/Users/zhuangmenghong/Desktop/exp_4v10a_00004-audio.mp4")
refs=[]
while True:
    ok,b=movie.read()
    if not ok:break
    refs.append(Image.fromarray(cv2.cvtColor(b,cv2.COLOR_BGR2RGB)))
movie.release()
fit=json.loads((o/"参考周期拟合.json").read_text("utf-8"))
def backdrop(im,box,dims):
    src=im.convert("RGBA").crop(box).resize(dims,Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",dims,(53,57,63,255));bg.alpha_composite(src)
    return bg.convert("RGB")
actual=[new["tracks"][j*2]["shoulder"][1] for j in range(37)]
rise=int(np.argmin(actual))+1
low=int(np.argmax(actual))+1
print("Shoulder peak and dip",rise,low)
choices=[(1,"开始抬升"),(rise,"肩背高点"),(min(rise+8,37),"回落与余摆"),(low,"屈膝低点")]
scale=.66
roi=(315,13,868,602)
clip=[backdrop(im,roi,(572,609)) for im in frames[:37]]
time=[round((f+1)*1000/24)-round(f*1000/24) for f in range(37)]
clip[0].save(o/"V037_参考摆幅待机.webp",save_all=True,append_images=clip[1:],duration=time,quality=92,method=5,loop=0)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
w,h=330,340
board=Image.new("RGB",(4*(w+10)+10,2*(h+40)+10),(25,29,35))
d=ImageDraw.Draw(board)
for idx,(f,l) in enumerate(choices):
    x=10+idx*(w+10)
    f0=int(fit["first_reference_frame"]+(f-1+8)%37)
    img=backdrop(refs[f0],(209,13,704,479),(w,h))
    board.paste(img,(x,10))
    d.text((x+1,354),f"参考 {f0/24:.2f} 秒  ·  {l}",font=font,fill=(231,233,237))
    img=backdrop(frames[f-1],roi,(w,h))
    board.paste(img,(x,390))
    d.text((x+1,734),f"V037 第 {f:02d} 帧  ·  {l}",font=font,fill=(231,233,237))
board.save(o/"V037_参考动作对照.png",optimize=True)
w,h=366,214
board=Image.new("RGB",(4*(w+10)+10,3*(h+38)+10),(26,30,35))
d=ImageDraw.Draw(board)
for idx,i in enumerate([1,4,7,10,13,16,19,22,25,28,34,38]):
    x=10+idx%4*(w+10);y=10+idx//4*(h+38)
    board.paste(backdrop(frames[i-1],(396,21,860,292),(w,h)),(x,y))
    d.text((x+3,y+h+5),f"第 {i:02d} 帧",font=font,fill=(231,233,237))
board.save(o/"V037_接缝关键帧验收.png",optimize=True)
