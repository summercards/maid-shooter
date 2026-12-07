from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[2]/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label
from scipy.signal import find_peaks
import numpy as np
import wave
import json

out=Path(__file__).parent
paths=sorted((out/'frames').glob('*.png'))
box=(254,38,754,236)
cols=6
tilew,tileh=250,122
canvas=Image.new('RGB',(cols*tilew,((len(paths)+cols-1)//cols)*tileh),'#1a2029')
font=ImageFont.load_default(size=12)
draw=ImageDraw.Draw(canvas)
stats=[]
for i,p in enumerate(paths):
    img=Image.open(p).convert('RGB')
    arr=np.asarray(img,dtype=np.int16)
    x,y=tilew*(i%cols),tileh*(i//cols)
    draw.text((x+5,y+3),f"{i:02d}  {i/24:.3f}s",fill="white",font=font)
    tile=img.crop(box).resize((250,99),Image.Resampling.LANCZOS)
    canvas.paste(tile,(x,y+17))
    crop=arr[80:186,600:780]
    r,g,b=crop.transpose((2,0,1))
    m=(r>170)&(g>150)&(b>58)&(r>g*.75)
    lab,n=label(m)
    cc=[]
    for idx in range(1,n+1):
        yy,xx=np.where(lab==idx)
        if len(xx)>8: 
            cc.append({"n":len(xx),"bbox_xyxy":[int(xx.min()+600),int(yy.min()+80),int(xx.max()+600),int(yy.max()+80)],"centroid":[round(xx.mean()+600,1),round(yy.mean()+80,1)]})
    cc=sorted(cc,key=lambda d:d['n'],reverse=True)
    stats.append({"frame":i,"s":round(i/24,6),"components":cc[:4]})
canvas.save(out/'opening_contact_sheet.png')
with wave.open(str(out/'opening_audio.wav')) as w:
    a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float64)
    rate=w.getframerate()
hop=round(rate*.002)
env=np.sqrt(np.mean(a[:len(a)//hop*hop].reshape((-1,hop))**2,axis=1))
peaks,_=find_peaks(env,distance=round(.045*rate/hop),prominence=550)
audio=[{"s":round(i*hop/rate,3),"rms":round(env[i],1)} for i in peaks]
(out/'timing_probe.json').write_text(json.dumps({"fps":24,"visual":stats,"audio_peaks":audio},indent=2))
for frame in stats:
    comps=frame["components"]
    if comps:
        print(frame["frame"], frame["s"], comps)
print("audio:",audio)
