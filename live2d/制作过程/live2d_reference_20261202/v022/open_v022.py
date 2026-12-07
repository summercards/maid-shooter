from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v021.blend",p.name
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
b=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-04_live2d_reference_v022/before_edits/v021_live_before_open_v022.blend")
assert not b.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(b),copy=True,compress=True)
if s.frame_current==6:
    folder=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v022")
    local=json.loads((folder/"action_v021.json").read_text("utf8"))["poses"]["6"]
    proof=json.loads((folder/"v022_edit_receipt.json").read_text("utf8"))["user_pose_channels"]
    origin={"location":"loc","rotation_euler":"rot","rotation_quaternion":"quat","scale":"scale"}
    changed=[]
    for item in proof:
        pb=r.pose.bones[item["bone"]]
        path=item["channel"]
        index=item["axis"]
        now=getattr(pb,path)[index]
        was=local[pb.name][origin[path]][index]
        expected=item["key_at_6"]
        if min(abs(now-expected),abs(now-was))>1e-5:
            changed.append((pb.name,path,index))
    assert not changed,changed
target=p.with_name("live2d_reference_puppet_v022.blend")
assert target.is_file() and b.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.60)
print(json.dumps({"opening":target.name,"user_work_snapshot":b.is_file()}))

