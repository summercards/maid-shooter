from pathlib import Path
import bpy,json,hashlib
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v022.blend" and s.frame_current==6
assert s["裙腰跟随骨骼"]=="pelvis"
r,=[o for o in s.objects if o.type=="ARMATURE"]
assert bpy.context.mode=="POSE" and r.show_in_front
receipt=json.loads(Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v022/v022_edit_receipt.json").read_text("utf8"))
for row in receipt["user_pose_channels"]:
    assert abs(getattr(r.pose.bones[row["bone"]],row["channel"])[row["axis"]]-row["key_at_6"])<=1e-6
pices={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
a=pices["skirt_front"]
tex,=set(n.image for m in a.data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE")
assert hashlib.sha256(bytes(tex.packed_file.data)).digest()==hashlib.sha256(Path(bpy.path.abspath(tex.filepath)).read_bytes()).digest()
areas=[(w,a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type=="VIEW_3D"]
w,area=max(areas,key=lambda x:x[1].width*x[1].height)
assert area.spaces.active.overlay.show_bones
print(json.dumps({"opened":p.name,"frame":s.frame_current,"pose_mode":bpy.context.mode,
   "v021_channels_preserved":len(receipt["user_pose_channels"]),"belt_and_bow_follow":"pelvis"}))

