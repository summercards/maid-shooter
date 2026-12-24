"""Cold check of the packed master, normalized weights, fixed UVs and V091 interface."""
import bpy,json,hashlib
import numpy as np
from pathlib import Path
from mathutils import Matrix
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks';s=bpy.context.scene;r=s['CharacterRig']
slots={k['key']:k for k in json.loads((P/'Art/slots.json').read_text())}
official=json.loads((P.parents[1]/'制作文档/流程复核/V091_空间与动作基准.json').read_text())
assert Path(bpy.data.filepath).resolve()==(P/'Rosalia_Base.blend').resolve()
assert not bpy.data.actions and not bpy.data.libraries and r['View']==0
assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1 and s.render.fps==24
def delta(a,b):return float(np.max(np.abs(np.array(a)-np.array(b))))
bounds={n:delta(r.data.bones[n].head_local,p) for n,p in official['rest_bone_heads_BU'].items()}
camera=official['review_camera']
space=max(delta(r.matrix_world,official['world_matrix']),delta(s.camera.matrix_world,camera['world_matrix']),abs(s.camera.data.ortho_scale-camera['ortho_scale']),*bounds.values())
assert space<1e-5
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==tuple(camera['resolution'])
assert s.camera.data.shift_x==s.camera.data.shift_y==0 and s.render.pixel_aspect_x==s.render.pixel_aspect_y==1
max_uv=max_weight=0
count=0
for ob in s.objects:
    if ob.type!='MESH':continue
    count+=1;t=slots[ob['part']]
    assert ob.parent==r and ob.modifiers[0].object==r and ob.data.library is None
    assert ob.active_material.name==('M00_LeftBack' if t['page']==1 else 'M01_Right')
    for p in ob.data.vertices:
        assert all(ob.vertex_groups[g.group].name in r.data.bones for g in p.groups)
        max_weight=max(max_weight,abs(sum(g.weight for g in p.groups)-1))
    rx,ry,w,h=t['rect'];u,v,uw,vh=t['slot']
    uvs=ob.data.uv_layers['AtlasUV'].data
    for loop in ob.data.loops:
        p=ob.data.vertices[loop.vertex_index].co
        x=p.x*500+953.04;y=889.245-p.z*500
        goal=((u+(x-rx)*uw/w)/1024,1-(v+(y-ry)*vh/h)/1024)
        max_uv=max(max_uv,delta(uvs[loop.index].uv,goal))
assert count==len(slots) and max_weight<2e-6 and max_uv<5e-7
files={im.name:im.filepath for im in bpy.data.images if im.source=='FILE' and im.name not in ('Render Result','Viewer Node')}
assert all(im.packed_file and im.filepath.startswith('//') and Path(bpy.path.abspath(im.filepath)).is_file() for im in bpy.data.images if im.name in files)
out=dict(blender=bpy.app.version_string,base_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),meshes=count,bones=len(r.data.bones),vertices=sum(len(m.vertices) for m in bpy.data.meshes),triangles=sum(len(m.polygons) for m in bpy.data.meshes),actions=len(bpy.data.actions),libraries=len(bpy.data.libraries),external_and_packed=files,rig_matrix=[list(row) for row in r.matrix_world],rest_head_errors_BU=bounds,space_error=space,max_weight_sum_error=max_weight,max_uv_error=max_uv,views={})
for i,k in enumerate('LBR'):
    r['View']=i;r.update_tag();bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    visible=[o for o in s.objects if o.type=='MESH' and len(o.evaluated_get(dg).data.vertices)]
    assert len(visible)==sum(t['view']==k for t in slots.values()) and all(o['view']==k for o in visible)
    out['views'][k]=len(visible)
    s.render.filepath=str(D/f'{k}_render.png');bpy.ops.render.render(write_still=True)
(D/'母版重开.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('COLD CHECK',count,max_weight,max_uv,out['views'])
