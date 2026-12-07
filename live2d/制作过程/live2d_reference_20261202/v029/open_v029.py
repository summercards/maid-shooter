import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
w=p/"制作过程/live2d_reference_20261202/v029"
old=p/"live2d_reference_puppet_v028.blend"
new=p/"live2d_reference_puppet_v029.blend"
assert Path(bpy.data.filepath) in (old,new)
assert json.loads((w/"render_v029_QA.json").read_text())["visible_changes_below_patch_midline"]==0
assert json.loads((w/"native_v029_QA.json").read_text())["mesh_uv_skin_atlas_identical"]
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        copy=w/"v028_切换前现场.blend"
        assert not copy.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
    join=next(o for o in bpy.context.scene.objects if o.get("layer_id")=="skirt_lace_back_join")
    current=[[[l.vertex_index,list(s.uv)] for l,s in zip(join.data.loops,layer.data)] for layer in join.data.uv_layers]
    expected=json.loads((w/"uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"]
    assert current==expected,"UV was edited again during verification"
    def switch():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(switch,first_interval=.5)
print(json.dumps({"opening":new.name}))

