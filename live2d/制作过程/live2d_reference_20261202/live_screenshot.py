import bpy
from pathlib import Path
view = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(area=view):
    bpy.ops.screen.screenshot_area(filepath=r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/blender_mcp_viewport.png")
print(bpy.context.scene.name, bpy.context.scene.frame_current, view.spaces.active.shading.type)

