"""Read the final standalone Blender file and compare its static interface with V091."""
from pathlib import Path
import bpy,json,hashlib
from mathutils import Matrix,Vector
P=Path(__file__).resolve().parents[1];s=bpy.context.scene;r=s['CharacterRig'];data=bpy.data;cam=s.camera
base=json.loads((P.parent.parent/'制作文档/流程复核/V091_空间与动作基准.json').read_text())
def mat(m):return [list(row) for row in m]
assert len(data.actions)==len(data.libraries)==0
sha=hashlib.sha256(Path(data.filepath).read_bytes()).hexdigest()
assert sha==json.load(open(P/'Review/04_母版重开.json'))['sha256']
assert r.matrix_world==Matrix.Identity(4) and r.name=='Amber'
assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1
assert s.render.resolution_percentage==100 and s.render.fps/s.render.fps_base==24 and (s.render.resolution_x,s.render.resolution_y)==(1672,941)
assert not s.render.use_border and s.render.pixel_aspect_x==s.render.pixel_aspect_y
assert abs(cam.data.ortho_scale-3.344)<1e-6 and (cam.location-Vector((-.23408,-6,.83749))).length<1e-6
assert not cam.data.shift_x and not cam.data.shift_y
out=dict(base=sha,world=mat(r.matrix_world),rig=r.name,controls=len(r.data.bones),actions=len(data.actions),libraries=len(data.libraries),rest={},images={},views={},meshes=len(data.meshes),vertices=sum(len(m.vertices) for m in data.meshes),triangles=sum(len(m.polygons) for m in data.meshes),camera=cam.name,frame=s.frame_current)
for k,v in base['rest_bone_heads_BU'].items():
 h=r.data.bones[k].head_local;err=(h-Vector(v)).length;assert err<1.e-6
 out['rest'][k]=dict(measured=list(h),delta_BU=err)
for im in data.images:
 if im.source!='FILE' or im.name=='Render Result':continue
 assert im.packed_file and im.filepath.startswith('//') and (P/im.filepath[2:]).is_file()
 check=hashlib.sha256(im.packed_file.data).hexdigest();assert check==hashlib.sha256((P/im.filepath[2:]).read_bytes()).hexdigest()
 out['images'][im.name]=dict(path=im.filepath,sha=check,space=im.colorspace_settings.name)
assert len(out['images'])==7 and len(data.materials)==2
for v in 'LBR':
 r['View']='LBR'.index(v);r.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 active=[o for o in s.objects if o.type=='MESH' and len(o.evaluated_get(dg).data.vertices)]
 assert len(active)==dict(L=18,B=15,R=19)[v] and all(o.get('view')==v for o in active)
 out['views'][v]=len(active)
print(out)
(P/'Review/Checks/interface.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
