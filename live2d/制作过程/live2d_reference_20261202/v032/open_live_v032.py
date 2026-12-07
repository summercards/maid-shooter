import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
current=Path(bpy.data.filepath)
assert current.name in ("live2d_reference_puppet_v029.blend","live2d_reference_puppet_v032.blend")
assert not bpy.data.is_dirty
target=root/"live2d_reference_puppet_v032.blend"
assert target.is_file()
def configure_v032():
    if Path(bpy.data.filepath)!=target:
        return None
    window=bpy.context.window or bpy.context.window_manager.windows[0]
    screen=window.screen
    right=next((a for a in screen.areas if a.type=="PROPERTIES"),None)
    if right is None:
        right=next((a for a in screen.areas if a.type=="IMAGE_EDITOR"),None)
    if right:
        right.type="IMAGE_EDITOR"
        right.ui_type="IMAGE_EDITOR"
        editor=right.spaces.active
        editor.image=bpy.data.images["live2d_head_atlas_v032.png"]
        editor.show_region_ui=False
        editor.show_region_toolbar=False
        region=next(r for r in right.regions if r.type=="WINDOW")
        with bpy.context.temp_override(window=window,area=right,region=region):
            bpy.ops.image.view_all(fit_view=True)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_mainfile(compress=True)
    return None
def load_v032():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    bpy.app.timers.register(configure_v032,first_interval=.8)
    return None
if current==target:
    bpy.app.timers.register(configure_v032,first_interval=.25)
else:
    bpy.app.timers.register(load_v032,first_interval=.25)
print("V032 scheduled for opening")
