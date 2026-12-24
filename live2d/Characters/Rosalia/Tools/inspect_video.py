"""Decode every frame and record the actual video stream, duration, chapters and file hash."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import cv2
p=argparse.ArgumentParser()
p.add_argument('mp4',type=Path);p.add_argument('report',type=Path);p.add_argument('--frames',type=int,required=True);p.add_argument('--fps',type=float,default=24)
a=p.parse_args();cap=cv2.VideoCapture(str(a.mp4));fps=cap.get(cv2.CAP_PROP_FPS);assert cap.isOpened()
fmt=int(cap.get(cv2.CAP_PROP_FOURCC));codec=''.join(chr((fmt>>i)&255) for i in (0,8,16,24))
count=0
while True:
    ok,frame=cap.read()
    if not ok:break
    if count==0:height,width=frame.shape[:2]
    assert frame.shape==(height,width,3)
    count+=1
cap.release();assert count==a.frames and abs(fps-a.fps)<.001
meta=subprocess.run(['ffmpeg','-v','error','-i',str(a.mp4),'-f','ffmetadata','pipe:1'],capture_output=True,text=True,check=True).stdout
d=dict(file=a.mp4.name,codec=codec,width=width,height=height,decoded_frames=count,fps=fps,seconds=count/fps,sha256=hashlib.sha256(a.mp4.read_bytes()).hexdigest(),container_metadata=meta)
a.report.write_text(json.dumps(d,ensure_ascii=False,indent=2));print(d['file'],width,height,count,fps,codec)
