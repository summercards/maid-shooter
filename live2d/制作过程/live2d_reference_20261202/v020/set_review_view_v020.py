from pathlib import Path
import bpy,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v020.blend"
assert s.frame_current==6 and bpy.context.mode=="POSE"
windows=bpy.context.window_manager.windows
for w in windows:
    for a in w.screen.areas:
        if a.type!="VIEW_3D":
            continue
        view=a.spaces.active
        ov=view.overlay
        ov.show_bones=True
        ov.show_overlays=True
        ov.show_relationship_lines=False
        ov.show_extras=False
        ov.show_floor=False
        ov.show_ortho_grid=False
        view.shading.type="MATERIAL"
        region=view.region_3d
        region.view_perspective="CAMERA"
        region.view_camera_zoom=6
        region.view_camera_offset=(0,0)
        a.tag_redraw()
prefs=bpy.context.preferences.filepaths
saved=prefs.save_version
try:
    prefs.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
finally:
    prefs.save_version=saved
print(json.dumps({"saved":p.name,"viewport":"MATERIAL + BONE OVERLAY","active_frame":s.frame_current}))

