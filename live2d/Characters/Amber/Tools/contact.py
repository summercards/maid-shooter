"""Reproject actual visible paint landmarks at the four V107 sample poses."""
from brand import *
slots=json.load(open(A/'slots.json'));mount=json.load(open(D/'Car/mount.json'));report={}
for shot,car in mount.items():
 v=shot[0];idx=np.array(load(A/f'{v}_ID.png'));res=report[shot]={}
 for part in ('Shoe.L','Shoe.R','Body'):
  t=next(t for t in slots if t['view']==v and t['name']==part)
  y,x=np.nonzero((idx[:,:,3]>=128)&(idx[:,:,:3]==t['color']).all(axis=-1))
  if part=='Body' and v in 'LR':
   choose=((x>=1150)&(x<=1220)) if v=='L' else ((x>824)&(x<876))
   x,y=x[choose],y[choose]
  bot=y.max();sx=float(np.median(x[y>=bot-2]))+.5;sy=float(bot)+.5
  m=np.array(car['cam_projection'])@np.array(car['matrices'][t['key']])
  a=m@np.array([(sx-953.04)/500,0,(889.245-sy)/500,1])
  uv=np.array([(a[0]/a[3]+1)*960,(1-a[1]/a[3])*540])
  ref='Boot contact • '+('0' if part.endswith('.L') else '1') if part.startswith('Shoe') else ('V104 • Left idle • torso contact on roof' if v=='L' else 'Cab roof • chest contact shadow')
  signal=car['car_points'][ref];assert not signal['hidden']
  res[part]=dict(ortho=[sx,sy],screen=np.round(uv,2).tolist(),in_frame=bool(0<=uv[0]<1920 and 0<=uv[1]<1080),reference=ref,shadow_center=signal['screen'],offset_xy=np.round(uv-signal['screen'],2).tolist(),visibility=('outside' if not (0<=uv[0]<1920 and 0<=uv[1]<1080) else 'occluded' if v=='B' and part=='Body' else 'partial' if v=='L' and part=='Shoe.R' else 'in_frame'))
  print(shot,part,res[part]['screen'],res[part]['offset_xy'])
(D/'Car/几何投影.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
