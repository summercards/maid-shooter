import sys
from pathlib import Path
import bpy

root = Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
smoke = argv == ["--smoke"]
source = root / ("standalone_smoke.blend" if smoke else "standalone_working.blend")
with bpy.data.libraries.load(str(source), link=False) as (available, loaded):
    assert len(available.scenes) == 1, available.scenes
    loaded.scenes = available.scenes
scene, = loaded.scenes
bpy.context.window.scene = scene
for old in list(bpy.data.scenes):
    if old != scene:
        bpy.data.scenes.remove(old)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 10
            space.shading.type = "MATERIAL"
            space.shading.studiolight_background_alpha = 0.0
            space.overlay.show_overlays = False
rig, = (obj for obj in scene.objects if obj.type == "ARMATURE")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root / ("smoke_candidate.blend" if smoke else "puppet_candidate.blend")), compress=True)

