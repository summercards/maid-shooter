import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
path=root/"live2d_reference_puppet_v028.blend"
assert Path(bpy.data.filepath)==path,bpy.data.filepath
scene=bpy.context.scene
ob=next(o for o in scene.objects if o.get("layer_id")=="skirt_lace_back_join")
assert len(ob.data.vertices)==10 and len(ob.data.polygons)==8 and not ob.hide_render and not ob.hide_get()
uv=ob.data.uv_layers.active.data
want=json.loads((root/"制作过程/live2d_reference_20261202/v028/chosen_uv_v028.json").read_text())["uv"]
for loop in ob.data.loops:
    u,v=want[loop.vertex_index]
    assert abs(uv[loop.index].uv.x*1024-u)<.001 and abs((1-uv[loop.index].uv.y)*1024-v)<.001
print(json.dumps({"version":path.name,"frame":scene.frame_current,"mode":bpy.context.mode,"uv_checked":len(uv)}))

