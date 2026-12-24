"""Cold read of the four scene markers in the linked V107 review copy. No scene saves."""
from pathlib import Path
import bpy, json, hashlib
from mathutils import Vector
P=Path(__file__).resolve().parents[1];D=P/'Review/Car'
s=bpy.context.scene;r=s['AmberRig'];old=s['CharacterRig'];src=json.load(open(D/'V107.json'))
sha=hashlib.sha256((P/'Amber_Base.blend').read_bytes()).hexdigest()
assert sha==json.load(open(P/'Review/04_母版重开.json'))['sha256']
assert r.parent==old.parent
def diff(a,b): return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
res=dict(base=sha,scene=Path(bpy.data.filepath).name,frames={})
for v,x in src.items():
 s.frame_set(x['frame']);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 rn=r.evaluated_get(dg);ro=old.evaluated_get(dg);c=s.camera.evaluated_get(dg)
 meshes=[o for o in s.objects if o.type=='MESH' and o.name.startswith('AM_') and not o.hide_render and len(o.evaluated_get(dg).data.vertices)]
 assert len(meshes)==dict(L=18,B=15,R=19)[v[0]] and all(o.get('view')==v[0] for o in meshes)
 assert all(Path(bpy.path.abspath(o.data.library.filepath)).resolve()==(P/'Amber_Base.blend').resolve() for o in meshes)
 assert all(o.hide_render for o in bpy.data.collections['Maid_Character'].all_objects if o.type=='MESH')
 d=diff(rn.matrix_world,ro.matrix_world);e=diff(c.matrix_world,x['cam']);f=diff(rn.matrix_world,x['mat'])
 assert max(d,e,f)<1e-6 and abs(c.data.lens-x['lens'])<1e-5
 assert [c.data.shift_x,c.data.shift_y]==x['shift']
 res['frames'][v]=dict(frame=x['frame'],active=len(meshes),same_parent=r.parent.name,linked=meshes[0].data.library.filepath,old_new_matrix_delta=d,vs_vehicle_matrix_delta=f,vs_camera_delta=e,lens=c.data.lens,scale=list(r.scale))
print(res);(D/'cold.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
