import bpy, json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
expected=Path(r"I:/工作项目/shellstrom2/ShellStorm2/art_source/characters/live2d_reference_study/live2d_reference_puppet_v022.blend")
target=p/expected.name
stage=p/"历史归档/迁移前"
state=json.loads((stage/"mcp_before_switch.json").read_text("utf8"))
old=Path(bpy.data.filepath)
assert target.is_file() and old in (expected,target)
assert not bpy.data.is_dirty, "File was edited after preflight"
assert not state["latest_snapshot"],"Manual edits present in migration snapshot"
def open_relocated():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
if old!=target:
    bpy.app.timers.register(open_relocated,first_interval=.55)
print(json.dumps({"current":str(old),"opening":str(target)},ensure_ascii=True))

