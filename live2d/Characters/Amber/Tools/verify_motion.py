"""Blender depsgraph checks and 120-frame real renders per view. Does not key or save a pose."""
import numpy as np, csv, json, sys, bpy,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from poses import *
tmp=Path(sys.argv[sys.argv.index('--')+1]);tmp.mkdir(parents=True,exist_ok=True)
assert len(bpy.data.actions)==len(bpy.data.libraries)==0
def coords(me):
 x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);return x.reshape(-1,3)
def UV(me):
 x=np.empty(len(me.loops)*2,'f');me.uv_layers['AtlasUV'].data.foreach_get('uv',x);return x.reshape(-1,2)
def tri(me):
 x=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',x);return x.reshape(-1,3)
def areas(co,idx):
 p=co[idx][:,:,[0,2]];a=p[:,1]-p[:,0];b=p[:,2]-p[:,0];return a[:,0]*b[:,1]-a[:,1]*b[:,0]
slots={i['key']:i for i in json.load(open(P/'Art/slots.json'))};stat=[];st={}
for o in s.objects:
 if o.type!='MESH':continue
 m=o.data;weights=[sum(g.weight for g in pt.groups if o.vertex_groups[g.group].name in r.pose.bones) for pt in m.vertices]
 assert all(0.999999<=n<=1.000001 for n in weights)
 co=coords(m);idx=tri(m);uv=UV(m)
 slot=slots[o['slot']];x,y,w,h=slot['rect'];u,v,uw,vh=slot['slot']
 px=co[idx.flatten()][:,[0,2]]*[500,-500]+[953.04,889.245]
 err=np.abs((px-[x,y])*[uw/w,vh/h]+[u,v]-(uv*[1024,-1024]+[0,1024]))
 st[o.name]=[idx,uv,areas(co,idx)]
 stat.append(dict(mesh=o.name,vertices=len(weights),triangles=len(idx),weight_error=max(abs(f-1) for f in weights),uv_error_px=float(err.max()),groups=[g.name for g in o.vertex_groups if g.name!='ViewMask']))
assert max(a['uv_error_px'] for a in stat)<.001
(C/'mesh.json').write_text(json.dumps(stat,indent=1))
s.render.image_settings.compression=18
partial='--left-only' in sys.argv
with (C/('binding_L.csv' if partial else 'binding.csv')).open('w',encoding='utf-8-sig',newline='') as stream:
 writer=csv.writer(stream);writer.writerow(['view','local_frame','meshes','vertices','flipped_triangles','min_area_ratio','max_uv_delta','max_vertex_delta_px','shoe_delta_px','palm_relative_error_px','bone_length_error_BU','phase'])
 for v in ('L' if partial else 'LBR'):
  angle(v);first={};sg='LBR'.index(v);pre='' if v=='L' else v+'.'
  for f in range(1,121):
   move(v,f);ev=visible();assert len(ev)==[18,15,19][sg]
   flip=0;count=0;mini=1;foot=0;change=0;du=0;contact=0
   dg=bpy.context.evaluated_depsgraph_get();pbr=r.evaluated_get(dg).pose.bones
   gr=pbr[pre+'Grip'];dgr=np.array(gr.head)-np.array(gr.bone.head_local)
   length=max(abs(b.length-b.bone.length) for b in pbr)
   for o in ev:
    assert o.get('view')==v
    me=o.data;co=coords(me);idx,uv,old=st[o.name];n=co.shape[0];count+=n
    if f==1:first[o.name]=co.copy()
    delta=co-first[o.name]
    mag=float(np.max(np.linalg.norm(delta,axis=1))*500)
    if 'Shoe.' in o.name:foot=max(foot,mag)
    if 'Palm.' in o.name or 'Prop' in o.name:contact=max(contact,float(np.max(np.linalg.norm(delta-dgr,axis=1))*500))
    change=max(change,mag);du=max(du,float(np.max(np.abs(UV(me)-uv))))
    rat=areas(co,idx)/old;flip+=int(np.sum(rat<=0));mini=min(mini,float(rat.min()))
   phase='neutral' if f in (1,120) else 'arms' if f<=26 else 'knees' if f<52 else 'hips' if f<74 else 'head' if f<96 else 'hair_bags_hem'
   writer.writerow([v,f,len(ev),count,flip,mini,du,change,foot,contact,length,phase]);stream.flush()
   assert not flip and foot<.001 and du<1.e-7 and contact<.001 and length<.00001 and (f!=120 or change<.0001)
   render(tmp/(v+f'{f:03}.png'))

if partial:
 old=(C/'binding.csv').read_text(encoding='utf-8-sig').splitlines()
 data=(C/'binding_L.csv').read_text(encoding='utf-8-sig').splitlines()+[l for l in old if l.startswith(('B,','R,'))]
 assert len(data)==361
 (C/'binding.csv').write_text('\n'.join(data)+'\n',encoding='utf-8-sig')
