from pathlib import Path
import bpy, json,sys,math
from mathutils import Vector
P=Path(__file__).resolve().parents[1];D=P/'Review';C=D/'Checks'
s=bpy.context.scene;r=s['CharacterRig']
def angle(v,R=r):
 R['View']='LBR'.index(v);R.update_tag();bpy.context.view_layer.update()
def move(v,f,R=r):
 # Frame 1-120 is an ephemeral range probe, never an Action. Offsets in review pixels.
 n=math.pi;ease=lambda a,b: math.sin(n*(f-a)/(b-a))**2 if a<f<b else 0.
 u=ease(1,31);h=ease(23,56);m=ease(46,77);l=ease(69,100);t=ease(92,120)
 sign=1 if v!='R' else -1
 for pb in R.pose.bones:
  if pb.constraints:continue
  pb.location=(0,0,0);pb.rotation_euler=(0,0,0)
 def put(k,x=0,y=0,a=0):
  pb=R.pose.bones[k];pb.location=(x/500,y/500,0);pb.rotation_euler[2]=math.radians(a)
 put('Shoulder.R',0,3*u);put('Shoulder.L',0,3*u)
 put('Elbow.R',2*sign*u,11*u);put('Elbow.L',2*sign*u,11*u);put('Grip',1*sign*u,4*u)
 put('Knee.L',-9*h,-5*h);put('Knee.R',7*h,-5*h)
 put('Hips',sign*(10*m-3*t),-8*h-2*m)
 put('Head',sign*1.8*l,1.0*l,sign*2.6*l)
 put('Bag.L',-1.5*t,4.5*t);put('Bag.R',1.8*t,4.0*t)
 put('Hem',0,3.6*t);put('Hair',-sign*4.6*t,3.4*t,-sign*1.2*t)
 R.update_tag();bpy.context.view_layer.update()
def render(path):
 s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
def visible():
 dg=bpy.context.evaluated_depsgraph_get();return [o.evaluated_get(dg) for o in s.objects if o.type=='MESH' and o.name.startswith('AM_') and len(o.evaluated_get(dg).data.vertices)]
if __name__=='__main__':
 for v in 'LBR':
  angle(v);move(v,1)
  actual=visible();print(v,len(actual),[o.name for o in actual][:3],flush=True)
  assert len(actual)==dict(L=18,B=15,R=19)[v] and all(o.get('view')==v for o in actual)
  render(D/f'Amber_{v}.png')
  for f in (16,40,61,84,106):
   move(v,f);render(C/f'{v}_test_{f}.png')
