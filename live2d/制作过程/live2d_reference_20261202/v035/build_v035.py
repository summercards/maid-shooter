import bpy
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==out/"V034_肩背修整前.blend"
target=root/"live2d_reference_puppet_v035.blend"
assert not target.exists()
scene=bpy.context.scene
old=bpy.data.images["live2d_parts_atlas_v034.png"]
asset=bpy.data.images.load(str(out/"live2d_parts_atlas_v035.png"))
asset.alpha_mode=old.alpha_mode
asset.colorspace_settings.name=old.colorspace_settings.name
asset.pack()
asset.filepath="//制作过程/live2d_reference_20261202/v035/live2d_parts_atlas_v035.png"
asset.packed_files[0].filepath=asset.filepath
routed=[]
for mat in bpy.data.materials:
    if not mat.use_nodes:continue
    for n in mat.node_tree.nodes:
        if n.type=="TEX_IMAGE" and n.image==old:
            n.image=asset
            routed.append(mat.name)
assert len(routed)==5,routed
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="IMAGE_EDITOR" and area.spaces.active.image==old:
            area.spaces.active.image=asset
scene.name="Live2D｜背面射击循环 v035"
scene.frame_set(6)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)=={"FINISHED"}
print(routed)
