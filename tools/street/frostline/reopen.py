"""Check a relocated copy of all four files in a fresh Blender process."""
import bpy, json, sys, os, math, numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
route=json.loads((root/'Review/route.json').read_text())
assert len(list(root.glob('**/*.blend')))==4
for p in sorted(root.glob('**/*.blend')):
 print('REOPEN',p)
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
 s=bpy.context.scene
 cam=s.camera
 assert s.render.fps == 24 and s.frame_start == 1 and s.frame_end == 288 and s.unit_settings.system=='METRIC'
 drive='Drive' in str(p.name)
 white='White' in str(p.name)
 src=json.loads((root/'Assets'/('white.json' if white else 'city.json')).read_text())
 assert len(bpy.data.libraries)==int(drive)
 for lib in bpy.data.libraries:
   print('LIBRARY',lib.name,lib.filepath,lib.is_missing)
   assert lib.filepath.startswith('//') and not lib.is_missing
 count=0
 for image in bpy.data.images:
   if image.source!='FILE':continue
   path=Path(bpy.path.abspath(image.filepath,library=image.library)).resolve()
   print('IMAGE',image.name,image.filepath,path,image.size[:],image.packed_file is not None)
   assert image.filepath.startswith('//') and all(image.size[:])
   if image.packed_file:
     assert image.name=='Contact.webp' and list(image.size)==[160,160]
   else:
     assert path.is_file() and path.is_relative_to(root)
     count+=1
 assert count==len(set(src['tiles'].values()))
 if not white:
   for name in ['Town','Palms','Drape','Buildings']:
     mat=bpy.data.materials[name]
     assert [n for n in mat.node_tree.nodes if n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.4)<1e-6]
   mat=bpy.data.materials['Asphalt']
   assert any(n.type=='TEX_IMAGE' and n.extension=='MIRROR' for n in mat.node_tree.nodes)
 maxerror=0
 for item in src['objects']:
   ob=bpy.data.objects[item['label']]
   mesh=ob.data
   assert len(mesh.polygons)*3==len(item['index'])
   assert mesh.materials[0].name==item['name']
   xyz=np.empty((len(mesh.vertices),3),np.float32)
   mesh.vertices.foreach_get('co',xyz.ravel())
   pos=np.array(item['pos']).reshape(-1,3)
   xyz[:,1]*=-1
   maxerror=max(maxerror,np.max(np.abs(xyz[:,[0,2,1]]-pos)))
   rgb=np.empty((len(mesh.vertices),4),np.float32)
   mesh.color_attributes['COLOR_0'].data.foreach_get('color',rgb.ravel())
   assert np.max(np.abs(rgb[:,:3].ravel()-np.array(item['color'])))<1e-5
   uv=np.empty((len(mesh.loops),2),np.float32)
   mesh.uv_layers.active.uv.foreach_get('vector',uv.ravel())
   uv[:,1]=1-uv[:,1]
   assert np.max(np.abs(uv-np.array(item['uv']).reshape(-1,2)[item['index']]))<1e-5
 print('GEO',len(src['objects']), 'maxerr',maxerror)
 assert maxerror<2e-5
 if drive:
   errors=[]
   for i,row in enumerate(route['frames'],1):
     s.frame_set(i)
     road=Vector(row['road'])
     eye=Vector(row['eye'])+road
     rot=Quaternion(row['rotation'])
     assert (cam.matrix_world.translation-eye).length<1e-5
     assert 1-abs(cam.matrix_world.to_quaternion().dot(rot))<1e-5
     for key in ['lens','shift_x','shift_y']:
       assert abs(getattr(cam.data,key)-row[key])<1e-5
     assert abs(bpy.data.objects['Horizon'].location.y-road.y)<1e-5
     assert abs(bpy.data.objects['Strip3'].location.y-(-246 if road.y<=17 else 0))<1e-5
     pt=eye+rot@Vector((.2,.75,-3))
     x,y,z=world_to_camera_view(s,cam,pt)
     expected=(.5+row['lens']/36*.2/3-row['shift_x'],.5+16/9*(row['lens']/36*.75/3-row['shift_y']))
     errors.append(math.dist([(x-expected[0])*1920,(y-expected[1])*1080],(0,0)))
   print('MAX ERROR',max(errors))
   assert max(errors)<.02
 else:
   assert cam.data.lens==26 and cam.data.shift_y==0 and (cam.location-Vector((0,0,2.62))).length<1e-6
   x,y,z=world_to_camera_view(s,cam,Vector((0,20,2.62)))
   assert abs(x-.5)+abs(y-.5)<1e-6
 print('PASS',s.name)

scene=root
for p in [scene/'Frostline_Base.blend',scene/'Review'/'Frostline_Drive.blend']:
 bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False, use_scripts=False)
 s=bpy.context.scene
 objs=[obj for obj in bpy.data.objects if obj.type=='MESH' and obj.data.shape_keys]
 print('WIND_COUNT',len(objs))
 assert len(objs)>0
 worst=0
 static_err=0
 for i in [1,24,57,101,141,179,229,281,288]:
  s.frame_set(i)
  graph=bpy.context.evaluated_depsgraph_get()
  for ob in objs:
   obj=ob.evaluated_get(graph)
   for a,b in zip(ob.data.vertices,obj.data.vertices):
    x,y,z=a.co
    t=route['frames'][i-1]['road'][1]/route['speed']
    sway=math.sin(t*1.7-y*.39+x*.08)+.34*math.sin(t*3.3-y*.81)
    cloth=ob.data.materials[0].name=='Drape'
    low,high=(5.6,8.2) if cloth else (1.7,7.3)
    u=min(1,max(0,(z-low)/(high-low)))
    smooth=u*u*(3-2*u)
    dx=sway*(.15*(1-smooth) if cloth else .087*smooth)
    err=abs(x+dx-b.co.x)
    worst=max(err,worst)
    if abs(dx)<1e-10: static_err=max(err,static_err)
 print('WIND_ERR',worst,static_err)
 assert worst<1e-5 and static_err<1e-6
 for mat in [o.data.materials[0] for o in objs]:
   nodes=mat.node_tree.nodes
   assert sum(n.type=='CAMERA' for n in nodes)==1
   assert sum(n.type=='MATH' and n.operation=='EXPONENT' for n in nodes)==1
   assert any(n.type=='MATH' and n.operation=='MULTIPLY' and abs(n.inputs[1].default_value+.0105**2)<1e-7 for n in nodes)
 sky=bpy.data.materials['Pacific'].node_tree.nodes
 sm=next(n for n in sky if n.type=='MAP_RANGE')
 assert sm.interpolation_type=='SMOOTHSTEP'
 assert abs(sm.inputs['From Min'].default_value-.1)<1e-7
 assert abs(sm.inputs['From Max'].default_value-.46)<1e-7
 print('PASS',p)
