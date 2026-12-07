from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2,numpy as np
from scipy.signal import find_peaks,savgol_filter
from scipy.ndimage import gaussian_filter1d

v=cv2.VideoCapture(r"C:/Users/zhuangmenghong/Desktop/exp_4v10a_00004-audio.mp4")
frames=[]
while True:
    ok,b=v.read()
    if not ok:break
    frames.append(b)
v.release()
assert len(frames)==192
regions={"shoe_left":(224,411,277,450),"shoe_right":(504,428,565,465),
         "knee_left":(310,251,346,283),"knee_right":(417,249,456,287),
         "waist":(382,96,448,128),"shoulder":(483,107,524,137),
         "head":(510,50,571,110),"elbow":(564,151,597,185),
         "waist_tail":(453,168,478,205),"hem_near_left":(298,123,329,169),
         "hem_near_right":(425,153,453,190)}
origin_mask={}
gray=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in frames]
for k,(x,y,r,b) in regions.items():
    mask=np.zeros(gray[0].shape,np.uint8)
    mask[y:b,x:r]=255
    pts=cv2.goodFeaturesToTrack(gray[0],maxCorners=28,qualityLevel=.025,minDistance=3,mask=mask,blockSize=4)
    origin_mask[k]=pts
params=dict(winSize=(25,25),maxLevel=3,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,40,.015))
all_tracks={}
for k,pts in origin_mask.items():
    traced=pts.copy()
    good=np.ones(len(pts),bool)
    positions=[traced[:,0,:].copy()]
    for i in range(1,len(gray)):
        moved,ok,_=cv2.calcOpticalFlowPyrLK(gray[i-1],gray[i],traced,None,**params)
        back,ok2,_=cv2.calcOpticalFlowPyrLK(gray[i],gray[i-1],moved,None,**params)
        z=np.linalg.norm(back[:,0]-traced[:,0],axis=1)
        good&=(z<1.4)&ok[:,0].astype(bool)&ok2[:,0].astype(bool)
        traced=moved
        pp=traced[:,0,:].copy()
        pp[~good]=np.nan
        positions.append(pp)
    paths=np.array(positions)
    # Use the same features throughout the working interval for a stable trace.
    alive=np.isfinite(paths[74,:,0])
    if alive.sum()<5:
        alive=np.isfinite(paths[48,:,0])
    pp=np.nanmedian(paths[:,alive,:]-paths[0,alive],axis=1)
    all_tracks[k]=pp
    print(k,int(alive.sum()))
cam_l=all_tracks["shoe_left"]
cam_r=all_tracks["shoe_right"]
fixed={}
for k,p in all_tracks.items():
    x,y,r,b=regions[k]
    s=np.clip(((x+r)/2-249)/(532-249),0.,1.3)
    cam=cam_l*(1-s)+cam_r*s
    # Heel compensation takes out frame translation and most early scale drift.
    z=p-cam
    z=gaussian_filter1d(z,1.15,axis=0)
    fixed[k]=z
    peaks=find_peaks(-z[:75,1],prominence=1.6,distance=11)[0].tolist()
    lows=find_peaks(z[:75,1],prominence=1.6,distance=11)[0].tolist()
    print(k,"peaks",peaks,"lows",lows,"p2p 0-61",z[:62].max(0)-z[:62].min(0))
d={"compensated":{k:arr[:75].tolist() for k,arr in fixed.items()},
   "shoe_displacement":{k:all_tracks[k][:75].tolist() for k in ("shoe_left","shoe_right")},
   "landmark_rectangles":regions,"height_reference":427}
(o/"视频动作测量.json").write_text(json.dumps(d,ensure_ascii=False,indent=2),"utf-8")
selected=(0,7,14,21,28,35,42,49,56,63,70,77)
f=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
w,h=306,218
board=Image.new("RGB",((w+10)*4+10,(h+34)*3+6),(32,35,42))
draw=ImageDraw.Draw(board)
for i,j in enumerate(selected):
    im=Image.fromarray(cv2.cvtColor(frames[j],cv2.COLOR_BGR2RGB)).crop((278,17,703,320))
    x=10+(i%4)*(w+10);y=8+i//4*(h+34)
    board.paste(im.resize((w,h)),(x,y))
    draw.text((x,y+h+5),f"{j/24:.2f} 秒  ·  第 {j+1} 帧",font=f,fill="white")
board.save(o/"参考前三秒.png",optimize=True)
