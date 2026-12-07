from pathlib import Path
import bpy,json
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
bone=r.pose.bones["bust"]
root=Path(__file__).resolve().parent
out=root/"probe"
out.mkdir(exist_ok=True)
meshes=[o for o in s.objects if o.type=="MESH"]
curves=[]
for n in range(1,14):
    s.frame_set(n)
    translation=bone.bone.matrix_local.to_3x3()@bone.location
    rig_delta=(bone.parent.matrix.inverted()@bone.matrix).to_translation()
    curves.append({"frame":n,"plane_local_px":[round(t*100,4) for t in translation],
                   "chest_relative":list(rig_delta),"angle_radians":float(bone.rotation_euler.z)})
(root/"v012_bust_channels.json").write_text(json.dumps(curves,indent=2),encoding="utf8")
for name in ("skirt_front","skirt_edge","skirt_back","skirt_lace","skirt_lace_back","leg_right","torso"):
    for o in meshes:o.hide_render=o.get("layer_id")!=name
    for n in (2,3,4,6):
        s.frame_set(n)
        s.render.filepath=str(out/f"{name}_{n:02}.png")
        bpy.ops.render.render(write_still=True)
