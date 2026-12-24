from source import *
from PIL import ImageChops
C=D/'Checks';parts=json.load(open(P/'Art/layers.json'))
pan=Image.new('RGB',(3*666,3*352),(44,49,62))
rows=[]
for j,v in enumerate('LBR'):
 a=Image.open(S/(v+'.png'));ref=np.array(a.getchannel('A'))>127;inside=nd.distance_transform_edt(ref)>8
 for i,sign in enumerate((-1,0,1)):
  out=Image.new('RGBA',(W,H))
  for t in reversed(parts):
   if t['view']!=v:continue
   im=Image.open(P/t['file']);x,y=t['rect'][:2];k=t['name'].split('.')[0]
   dx,dy={'Hair':(3,-4),'Head':(2,-2),'Sleeve':(-2,-4),'Bag':(1,-5),'Arm':(-1,-2),'Palm':(0,-2),'Prop':(0,-2),'Shorts':(0,-2)}.get(k,(0,0))
   out.alpha_composite(im,(x+sign*dx,y+sign*dy))
  out.save(C/f'{v}_lap{i}.png');m=np.array(out.getchannel('A'))>127
  err=inside&~m; y,x=np.nonzero(err);print(v,i,len(x),(x.min(),x.max(),y.min(),y.max()) if len(x) else None)
  if len(x):
   print([list(map(int,w)) for w in cv2.connectedComponentsWithStats(err.astype('uint8'))[2][1:] if w[4]>1][:12])
  rows.append(dict(view=v,sign=sign,missing=int(err.sum()),reference_interior=int(inside.sum()),full_difference=int(np.any(np.array(out)!=np.array(a),axis=2).sum()) if not sign else None))
  x0={'L':810,'B':728,'R':580}[v];box=(x0,36 if v=='B' else 66,x0+666,388 if v=='B' else 418)
  im=out.crop(box);pan.paste(im,(666*i,352*j),im.getchannel('A'))
pan.save(C/'lap.jpg',quality=96);(C/'lap.json').write_text(json.dumps(rows,indent=2))
