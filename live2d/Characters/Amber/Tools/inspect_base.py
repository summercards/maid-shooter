import bpy,json,hashlib
from pathlib import Path
s=bpy.context.scene
d=Path(bpy.data.filepath);cam=s.camera
info=dict(path=d.name,sha256=hashlib.sha256(d.read_bytes()).hexdigest(),version=bpy.app.version_string,scene=s.name,props={k:str(s[k]) for k in s.keys()},collections=list(bpy.data.collections.keys()),objects=[(o.name,o.type) for o in s.objects],libraries=list(bpy.data.libraries.keys()),actions=list(bpy.data.actions.keys()),units=[s.unit_settings.system,s.unit_settings.scale_length],camera=[cam.name, list(cam.location),list(cam.rotation_euler),cam.data.type,cam.data.ortho_scale,cam.data.shift_x,cam.data.shift_y] if cam else None,format=[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.render.fps_base],materials=list(bpy.data.materials.keys()),rigs={r.name:[b.name for b in r.bones] for r in bpy.data.armatures},images=list(bpy.data.images.keys()))
print(json.dumps(info,ensure_ascii=False))
p=d.parent/'Review'/('01_建档重开.json' if not bpy.data.meshes else '04_母版重开.json')
if not p.exists() or bpy.data.meshes:p.write_text(json.dumps(info,ensure_ascii=False,indent=2))
