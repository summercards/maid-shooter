"""Screen silhouette, contact and static reassembly checks using actual render alpha."""
from pathlib import Path
import cv2, csv,json,numpy as np,sys
from PIL import Image
P=Path(__file__).resolve().parents[1];S=P/'Source';D=P/'Review';C=D/'Checks';W,H=1672,941
def read(p):return cv2.cvtColor(cv2.imread(str(p),cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA)
def metrics(a,v):
 m=a[:,:,3]>=128;yy,xx=np.nonzero(m);cx={'L':971,'B':960,'R':956}[v]
 d=dict(box=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],w=int(np.ptp(xx)+1),h=int(np.ptp(yy)+1),area=round(float(m.mean()),6))
 for side in 'LR':
  mask=xx<cx if side=='L' else xx>=cx;row=int(yy[mask].max())
  d['sole.'+side]=[round(float(np.median(xx[(yy>=row-2)&mask])),1),row]
 return d
def compare(a,b):
 i=a[:,:,3]>=128;j=b[:,:,3]>=128
 return dict(silhouette_iou=float((i&j).sum()/(i|j).sum()),rgb_mae=float(np.abs(a[i,:3].astype('f')-b[i,:3]).mean()),rgba_mismatch=int(np.any(a!=b,axis=2).sum()))
if __name__=='__main__':
 rows={};tmp=Path(sys.argv[1])
 with open(C/'render.csv','w',encoding='utf-8-sig',newline='') as file:
  wr=csv.writer(file);wr.writerow(['view','local_frame','heel_L_y','heel_R_y','shoe_roi_changed_alpha128_px','large_interstitial_holes','small_unexpected_voids','max_new_void_area','return_rgb_mae'])
  for v in 'LBR':
   aa=read(S/(v+'.png'));bb=read(D/f'Amber_{v}.png');old=read(D/f'V091_{v}.png');u=read(C/f'{v}_reassembled.png');p=read(C/f'{v}_atlas.png')
   k=rows[v]=dict(source=metrics(aa,v),old=metrics(old,v),base=metrics(bb,v),render=compare(aa,bb),atlas=compare(aa,p),reassembly=compare(aa,u))
   mx=0;ref=bb[:,:,3]>=128;lo={'L':815,'B':815,'R':814}[v];minx={'L':637,'B':638,'R':600}[v]
   def voids(m):
    # Compare only closed voids, registering the torso with the measured hip offset.
    m=np.uint8(~m);n,labels,stats,centres=cv2.connectedComponentsWithStats(m)
    return [tuple(map(int,r)) for r in stats[1:] if r[0]>0 and r[1]>0 and r[1]>190 and r[4]>=5]
   refholes=voids(ref)
   for f in range(1,121):
    a=read(tmp/f'{v}{f:03}.png');m=a[:,:,3]>=128;d=metrics(a,v)
    shoe_delta=int(np.count_nonzero(ref[lo:]!=m[lo:]));mx=max(mx,shoe_delta)
    holes=voids(m);bad=[e for e in holes if not any(abs(e[0]-q[0])<=16 and abs(e[1]-q[1])<=18 for q in refholes)]
    wr.writerow([v,f,d['sole.L'][1],d['sole.R'][1],shoe_delta,len(holes),len(bad),max([q[-1] for q in bad]+[0]),compare(bb,a)['rgb_mae'] if f in (1,120) else ''])
    if f==120:k['return']=compare(bb,a)
   k['max_shoe_change_px']=mx;print(v,k,flush=True)
 (C/'measured.json').write_text(json.dumps(rows,indent=2))
