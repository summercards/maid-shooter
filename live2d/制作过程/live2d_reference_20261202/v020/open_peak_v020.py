from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v019.blend"
b=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-04_live2d_reference_v020/before_edits/active_v019_before_open.blend")
assert not b.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(b),copy=True,compress=True)
t=p.with_name("live2d_reference_puppet_v020.blend")
assert t.is_file()
def open_result():
    bpy.ops.wm.open_mainfile(filepath=str(t))
    return None
bpy.app.timers.register(open_result,first_interval=.65)
print(json.dumps({"opening":t.name,"snapshot":b.is_file()}))

