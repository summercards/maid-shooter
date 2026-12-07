import bpy
from pathlib import Path
o=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v032")
window=bpy.context.window or bpy.context.window_manager.windows[0]
with bpy.context.temp_override(window=window):
    print(bpy.ops.screen.screenshot(filepath=str(o/"Blender_V032_场景验收.png")))
