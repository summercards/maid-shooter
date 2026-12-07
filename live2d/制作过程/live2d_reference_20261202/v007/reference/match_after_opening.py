from pathlib import Path
import json
import sys
from PIL import Image
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parents[1]/'_pydeps'))
import cv2
import numpy as np
meta=json.loads((p/'clipboard_metadata.json').read_text(encoding='utf-8-sig'))
frames=[cv2.cvtColor(np.asarray(Image.open(f)),cv2.COLOR_RGB2GRAY) for f in sorted((p/'all_frames').glob('*.jpg'))]
for idx,scales in ((1,np.arange(.28,.391,.004)),(0,np.arange(.7,1.25,.024))):
    tmp=cv2.cvtColor(np.asarray(Image.open(meta[idx]['FullName']).convert('RGB')),cv2.COLOR_RGB2GRAY)
    matches=[]
    for k in scales:
        t=cv2.resize(tmp,None,fx=.5*k,fy=.5*k,interpolation=cv2.INTER_AREA)
        for i,f in enumerate(frames):
            c=cv2.matchTemplate(f,t,cv2.TM_CCOEFF_NORMED)
            _,score,_,(x,y)=cv2.minMaxLoc(c)
            matches.append((score,i,float(k),x*2,y*2,t.shape[1]*2,t.shape[0]*2))
    scores={}
    for m in sorted(matches,reverse=True):
        scores.setdefault(m[1],m)
    report=list(scores.values())[:15]
    (p/f'full_video_match_{idx}.json').write_text(json.dumps(report,indent=2))
    print(idx,report,flush=True)
