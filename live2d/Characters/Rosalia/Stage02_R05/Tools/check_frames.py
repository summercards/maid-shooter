"""Recheck the delivered artwork, neutral pose, camera registration, loops and reverse sampling."""
from pathlib import Path
from zipfile import ZipFile
import sys, json, csv
from PIL import Image
import numpy as np
import cv2
from locks import ROOT,OLD,CHECKS,ART,NAMES,box,key,save_json
from motion import clips,views
cache=Path(sys.argv[1])
cv2.setNumThreads(1)
def path(n,f,d='native'):
    return cache/d/f'{n}_{f:04d}.png'
def data(p):
    a=cv2.imread(str(p),-1)
    assert a is not None and a.shape==(941,1672,4),p
    return a
def delta(a,b):
    # Premultiply before comparing so RGB dilation outside the drawing is immaterial.
    aa,ab=a[:,:,3:4].astype('i4'),b[:,:,3:4].astype('i4')
    rgb=np.abs(a[:,:,:3]*aa-b[:,:,:3]*ab)/255
    dd=np.maximum(np.max(rgb,axis=2),np.abs(aa-ab)[:,:,0])
    return dict(max_delta=round(float(dd.max()),3),mean_delta=round(float(dd.mean()),6),above_16=int((dd>16).sum()))
def stats():
    results={}
    for p,v in views.items():
        m=json.loads((ART/f'Candidates/{v}_receipt.json').read_text())
        assert m['model']=='gemini-nano-banana-3' and m['saved_image_count']==4
        with ZipFile(ART/f'Rosalia_{v}.ora') as file:
            assert file.testzip() is None
            assert all('data/Hair.'+n+'.png' in file.namelist() for n in NAMES)
            assert file.read('mergedimage.png')==(ART/f'Poses/{v}.png').read_bytes()
        a=data(ART/f'Poses/{v}.png')
        b=data(OLD/f'Art/Poses/{v}.png')
        x,y,w,h=box(v)
        outside=np.any(a!=b,axis=2);outside[y:y+h,x:x+w]=False
        results[v]={'native_pose_vs_R04':delta(a,b),'changed_outside_crop':int(outside.sum())}
        assert not outside.any()
    return results
def diagnostic():
    review={'layers':stats(),'source_count':0,'reverse_count':0,'endpoints':{},'reverse':{},'split':{}}
    for n,N in clips.items():
        for f in range(1,N+1):
            p=path(n,f)
            with Image.open(p) as img:
                assert img.size==(1672,941)
                img.verify()
            review['source_count']+=1
        if n.startswith('Turn'):
            side,dest=n.split('_')[1:]
            values=[]
            for f in range(1,N+1):
                a=data(path(n,f))
                b=data(path(n,f,'reverse'))
                if np.array_equal(a,b):
                    values.append(0)
                else:
                    values.append(int(np.count_nonzero(np.any(a!=b,axis=2))))
            review['reverse'][n]=dict(frames=N,mismatched_frames=int(np.count_nonzero(values)),max_different_px=max(values))
            review['reverse_count']+=N
        else:
            side=dest=n.split('_')[1]
        for i,pose in ((1,side),(N,dest)):
            a=data(path(n,i))
            b=data(path('Idle_'+pose,1))
            review['endpoints'][n+f'_{i}']=delta(a,b)
    for n in ('Idle_Left','Idle_Back','Idle_Right','Settle_Left','Settle_Right'):
        count=clips[n] if n not in ('Idle_Left','Idle_Right') else 1
        bounds=[]
        for lock in NAMES:
            for f in range(1,count+1):
                p=cache/'split'/f'{n}_{f:04d}_{lock}.png'
                a=cv2.imread(str(p),-1)
                assert a is not None and a.shape[1]==740 and a.shape[2]==4,p
                y,x=np.nonzero(a[:,:,3]>24)
                assert len(x)>50 and min(x)>0 and min(y)>0 and max(x)<739 and max(y)<a.shape[0]-1,p
                bounds.append([int(min(x))+600,int(min(y)),int(max(x))+601,int(max(y))+1])
        review['split'][n]=dict(passes=len(bounds),bounds=[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)])
    save_json(CHECKS/'渲染与拆层复核.json',review)
    print(review['reverse'],review['split'],review['layers'])
    print({n:v['above_16'] for n,v in review['endpoints'].items() if v['above_16']})
    assert review['source_count']==327 and review['reverse_count']==110
    assert sum(r['passes'] for r in review['split'].values())==545
if __name__=='__main__':diagnostic()
