from pathlib import Path
import bpy

root = Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202")
source = root / "standalone_working.blend"
with bpy.data.libraries.load(str(source), link=False) as (available, loaded):
    assert len(available.scenes) == 1, available.scenes
    loaded.scenes = available.scenes
scene, = loaded.scenes
bpy.context.window.scene = scene
for old_scene in list(bpy.data.scenes):
    if old_scene != scene:
        bpy.data.scenes.remove(old_scene)
for obj in list(bpy.data.objects):
    if obj.users == 0:
        bpy.data.objects.remove(obj)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 7
            space.shading.type = "MATERIAL"
            space.shading.studiolight_background_alpha = 0.0
            space.overlay.show_overlays = False
rig, = (obj for obj in scene.objects if obj.type == "ARMATURE")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
scene.frame_set(1)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root / "puppet_candidate.blend"), compress=True)


