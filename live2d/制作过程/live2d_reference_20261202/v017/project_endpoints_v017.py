from pathlib import Path
import json, re
import bpy
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
scene=bpy.context.scene
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
act=rig.animation_data.action
names=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","skirt_bow")
parts={o["layer_id"]:o for o in scene.objects if o.get("layer_id") in names}
record={"camera":scene.camera.name,"res":[scene.render.resolution_x,scene.render.resolution_y], "triangles":{}, "end":scene.frame_end,"curves":{}}
rw,rh=record["res"]
for f in (scene.frame_start,scene.frame_end,scene.frame_end+1):
    scene.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    per_frame={}
    for tag,ob in parts.items():
        we=ob.evaluated_get(deps)
        mesh=we.data
        mesh.calc_loop_triangles()
        pixels=[]
        for vertex in mesh.vertices:
            cam=world_to_camera_view(scene,scene.camera,we.matrix_world@vertex.co)
            pixels.append((cam.x*rw,(1-cam.y)*rh))
        uv=mesh.uv_layers["Atlas UV"]
        per_frame[tag]={"p":pixels,
                        "tri":[{"uv":[(uv.data[i].uv.x*1024,(1-uv.data[i].uv.y)*1024) for i in t.loops],"v":list(t.vertices)}
                               for t in mesh.loop_triangles]}
    record["triangles"][f]=per_frame
for c in act.fcurves:
    match=re.match(r'pose.bones\["([^"]+)"\]\.',c.data_path)
    bone=match[1] if match else c.data_path
    v1,v12,v13=(float(c.evaluate(f)) for f in (1,12,13))
    if abs(v12-v1)>2e-8 or abs(v13-v1)>2e-8:
        record["curves"][c.data_path+":"+str(c.array_index)]={"bone":bone,"value":[v1,v12,v13],"ks":[list(p.co) for p in c.keyframe_points]}
(root/"project_screen_v017.json").write_text(json.dumps(record,ensure_ascii=False),encoding="utf8")
print(json.dumps({"changed":len(record["curves"]),"targets":sorted(set(v["bone"] for v in record["curves"].values()))},ensure_ascii=False))

