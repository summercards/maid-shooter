import bpy, json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v023"
base=root/"live2d_reference_puppet_v022.blend"
assert Path(bpy.data.filepath)==base, bpy.data.filepath
scene=bpy.context.scene
width=scene.render.resolution_x * scene.render.resolution_percentage/100
height=scene.render.resolution_y * scene.render.resolution_percentage/100
def px(co):
    p=world_to_camera_view(scene,scene.camera,co)
    return [round(p.x*width,4), round((1-p.y)*height,4),round(p.z,6)]
data={"filepath":bpy.data.filepath,"dirty":bpy.data.is_dirty,"frame":scene.frame_current,"size":[width,height],
      "camera":[scene.camera.name,scene.camera.data.type],"parts":{}}
keep={"skirt_lace","skirt_lace_back","skirt_back","skirt_front","skirt_edge"}
for obj in scene.objects:
    if obj.type!="MESH": continue
    key=obj.get("layer_id",obj.name)
    a={"name":obj.name,"depth":obj.location.z,"hidden":[obj.hide_render,obj.hide_viewport,obj.hide_get()],
       "vertices":len(obj.data.vertices),"properties":{k:str(obj[k]) for k in obj.keys()},
       "materials":[[m.name,[(n.image.name,n.interpolation,n.extension) for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]] for m in obj.data.materials],
       "xy":[px(obj.matrix_world@v.co) for v in obj.data.vertices]}
    if key in keep or any(x in key for x in ("hip","pant","pelvis","thigh","leg")):
        a["vertices_info"]=[{"local":list(v.co),"groups":{obj.vertex_groups[g.group].name:g.weight for g in v.groups}} for v in obj.data.vertices]
        a["faces"]=[list(f.vertices) for f in obj.data.polygons]
        a["loop_uv"]=[[list(obj.data.uv_layers.active.data[l].uv) for l in f.loop_indices] for f in obj.data.polygons]
    data["parts"][key]=a
backup=out/"v022_before_lining_changes.blend"
if not backup.exists():
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
(out/"scene_info.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
print(json.dumps({k:v for k,v in data.items() if k!="parts"},ensure_ascii=False))
print(json.dumps({k:[a["name"],a["depth"],a["hidden"],a["vertices"],a["properties"]] for k,a in data["parts"].items()},ensure_ascii=True))

