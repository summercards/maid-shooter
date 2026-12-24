"""Read the finished MP4 and compare local frames with the source composite."""
from review import *
import cv2,re
video=D/'Amber_第一阶段_四章对照.mp4'
ff=subprocess.run(['ffmpeg','-hide_banner','-i',str(video)],stderr=subprocess.PIPE).stderr.decode()
chapters=re.findall(r'Chapter #0:\d+: start (\S+), end (\S+)\s+Metadata:\s+title\s+: (.*)',ff)
assert [(float(a),float(b)) for a,b,t in chapters]==[(0,10),(10,25),(25,40),(40,75)]
cap=cv2.VideoCapture(str(video))
assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS)==24
sheet=Image.new('RGB',(3*512,5*288),ink)
i=0;checks=[]
while True:
 ok,frm=cap.read()
 if not ok:break
 assert frm.shape==(1080,1920,3)
 seg,f=divmod(i,120)
 if f==0:bg=static(seg)
 thumb=[48,58,84,40,83,3,58,56,15,60,105,20,22,21,25][seg]
 if f in (0,thumb,119) or (seg in (8,9,10) and f in (15,39,60,83,105)):
  rgb=cv2.cvtColor(frm,cv2.COLOR_BGR2RGB)
  if f==thumb:sheet.paste(Image.fromarray(rgb).resize((512,288),Image.Resampling.LANCZOS),((seg%3)*512,(seg//3)*288))
  ref=np.asarray(compose(seg,f,bg));diff=cv2.absdiff(rgb,ref)
  checks.append(dict(frame=i+1,shot=seg+1,local=f+1,mae_left=round(float(diff[:,:960].mean()),3),mae_right=round(float(diff[:,960:].mean()),3)))
 i+=1
cap.release()
assert i==1800
worst=max(max(row['mae_left'],row['mae_right']) for row in checks)
assert worst<5
(C/'video.json').write_text(json.dumps(dict(file=video.name,width=1920,height=1080,fps=24,frames=i,duration=i/24,chapters=chapters,checks=checks,max_half_mae=worst),ensure_ascii=False,indent=2))
sheet.save(D/'视频抽查.jpg',quality=94)
print(i,len(checks),worst)
