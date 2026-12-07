import bpy,json,sys
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
source=out/"v027_调整前现场.blend"
dest=root/"live2d_reference_puppet_v028.blend"
assert Path(bpy.data.filepath)==source and not dest.exists()
assert all(json.loads((out/"capture_compatible.json").read_text()).values())
scene=bpy.context.scene
o=next(o for o in scene.objects if o.get("layer_id")=="skirt_lace_back_join")
new=json.loads((out/"chosen_uv_v028.json").read_text("utf8"))
assert len(new["uv"])==len(o.data.vertices)==10
layer=o.data.uv_layers.active
assert len(o.data.uv_layers)==1 and layer.active_render
for node in o.data.materials[0].node_tree.nodes:
    if node.type=="UVMAP":
        assert node.uv_map==layer.name
    if node.type=="TEX_IMAGE":
        assert node.image and node.image.name=="live2d_reference_atlas_v023.png" and node.image.packed_file
for loop in o.data.loops:
    u,v=new["uv"][loop.vertex_index]
    assert 510.<=u<=705. and 433.<=v<=561.
    layer.data[loop.index].uv=(u/1024.,1.-v/1024.)
o.data.update()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
render=out/"renders"
render.mkdir(exist_ok=True)
def shot(frame,stem):
    scene.frame_set(int(frame),subframe=frame%1.)
    scene.render.filepath=str(render/f"{stem}_{int(round(2*frame)):02d}.png")
    bpy.ops.render.render(write_still=True)
for frame in (i/2 for i in range(2,27)):
    shot(frame,"frame")
objs=[ob for ob in scene.objects if ob.type=="MESH"]
hidden={ob:ob.hide_render for ob in objs}
for ob in objs:
    ob.hide_render=(ob!=o)
for frame in (5,6,7):
    shot(frame,"join_only")
for ob,hide in hidden.items():
    ob.hide_render=hide

