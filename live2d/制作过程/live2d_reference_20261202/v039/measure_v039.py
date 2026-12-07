import bpy,json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
o=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.frame_end==37
r=next(o for o in s.objects if o.type=="ARMATURE")
p=r.pose.bones
meshes={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and o.get("layer_id") and not o.hide_render}
rear=meshes["pelvis"]
idx=[v.index for v in rear.data.vertices if (lambda u:6.82<u.x<7.75 and u.y>6.75)(rear.matrix_world@v.co)]
assert len(idx)>0,idx
def cu(v):
    q=world_to_camera_view(s,s.camera,v)
    return [q.x*s.render.resolution_x,(1-q.y)*s.render.resolution_y]
data=[]
for i in range(149):
    s.frame_set(1+i//4,subframe=(i%4)/4)
    evaluated=rear.evaluated_get(bpy.context.evaluated_depsgraph_get())
    avg=sum((evaluated.matrix_world@evaluated.data.vertices[j].co for j in idx),Vector())/len(idx)
    info={"frame":1+i/4,"rear":cu(avg),"arch":cu(p["idle_rear_hip_lift"].head),
          "hem_left":cu(p["cloth_red_near_01_hem"].tail),"hem_right":cu(p["cloth_red_near_05_hem"].tail),
          "rim_inside":cu(p["cloth_lace_near_05_hem"].tail),"waist":cu(p["waist_bow_knot"].head)}
    for side in ("left","right"):
        a,b,f=[p[f"{n}_{side}"] for n in ("thigh","calf","foot")]
        info[side]={"bend":math.degrees((a.tail-a.head).angle(b.tail-b.head)),
                    "ankle_error":(b.tail-f.head).length*100,"t":a.length/a.bone.length,"c":b.length/b.bone.length}
        info["knee_"+side]=cu(b.head)
    thigh=p["thigh_right"]
    direction=(thigh.tail-thigh.head).normalized()
    end=p["cloth_red_near_05_hem"].tail
    info["right_hem_from_hip_along_thigh"]=(end-thigh.head).dot(direction)*100
    data.append(info)
metrics={}
for side in ("left","right"):
    metrics[side]={k:[min(x[side][k] for x in data),max(x[side][k] for x in data)]
                       for k in ("bend","ankle_error","t","c")}
left_min=min(data,key=lambda x:x["left"]["bend"])
left_max=max(data,key=lambda x:x["left"]["bend"])
skirt_min=min(data,key=lambda x:x["hem_left"][1])
def local_rise(name):
    return left_min[name][1]-left_max[name][1]
stats={"legs":metrics,"straight_frame":left_min["frame"],"bent_frame":left_max["frame"],
       "skirt_peak_frame":skirt_min["frame"],"rear_rise_px":local_rise("rear"),
       "arch_rise_px":local_rise("arch"),"left_hem_rise_px":local_rise("hem_left"),
       "right_hem_rise_px":local_rise("hem_right"),
       "right_hem_rise_along_thigh_px":left_min["right_hem_from_hip_along_thigh"]-left_max["right_hem_from_hip_along_thigh"],
       "poses":[left_min,left_max,skirt_min]}
(o/"动作量化验收.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(stats,ensure_ascii=True))
left=metrics["left"]["bend"]; right=metrics["right"]["bend"]
assert right[1]-right[0]<.68*(left[1]-left[0])
assert all(metrics[k]["ankle_error"][1]<.1 for k in metrics)
assert all(0.9999<=metrics[k][b][0]<=metrics[k][b][1]<1.0065 for k in metrics for b in ("t","c"))
