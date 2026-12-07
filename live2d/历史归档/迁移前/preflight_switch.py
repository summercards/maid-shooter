import bpy, os, json
from pathlib import Path
target=Path(r"I:/工作项目/女仆射击/live2d")
expected=Path(r"I:/工作项目/shellstrom2/ShellStorm2/art_source/characters/live2d_reference_study/live2d_reference_puppet_v022.blend")
outfile=target/"历史归档/迁移前/mcp_before_switch.json"
actual=Path(bpy.data.filepath)
assert actual==expected or actual==target/expected.name,actual
was_dirty=bpy.data.is_dirty
if was_dirty:
    from datetime import datetime
    backup=outfile.parent/("v022_切换前最新现场_"+datetime.now().strftime("%H%M%S")+".blend")
    assert not backup.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
    assert backup.is_file()
else:
    backup=None
state={"file":str(actual),"cwd":os.getcwd(),"dirty":was_dirty,"latest_snapshot":str(backup) if backup else None,
       "frame":bpy.context.scene.frame_current,"mode":bpy.context.mode}
if Path.cwd().is_relative_to(Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202")):
    os.chdir(target)
outfile.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(state,ensure_ascii=True))
