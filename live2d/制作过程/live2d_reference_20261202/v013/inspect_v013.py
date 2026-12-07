"""Evaluate the real Blender scene output and preserve reusable frame measurements."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--mode", choices=("reference","draft","final"), required=True)
parser.add_argument("--render", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
scene = bpy.context.scene
rig, = [obj for obj in scene.objects if obj.type=="ARMATURE"]
fire = rig.animation_data.action
idle = scene["待机动作对象"]
review = scene["高抬动作对象"]
objects = {obj["layer_id"]: obj for obj in scene.objects if "layer_id" in obj}
skirts = sorted(n for n in objects if n.startswith("skirt"))
body = sorted(n for n in objects if n not in skirts and n not in {"pelvis","torso"})
meshes = [obj for obj in scene.objects if obj.type=="MESH"]

def locked_curve_key(action):
    original = {}
    for curve in action.fcurves:
        if curve.data_path.startswith(('pose.bones["cloth_','pose.bones["bust"]')): continue
        key = curve.data_path + "/" + str(curve.array_index)
        original[key] = [(tuple(k.co), tuple(k.handle_left), tuple(k.handle_right),
                          k.interpolation, k.easing) for k in curve.keyframe_points]
    return hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()

def points():
    result={}
    graph=bpy.context.evaluated_depsgraph_get()
    for key, ob in objects.items():
        model=ob.evaluated_get(graph)
        result[key]=np.array([tuple(model.matrix_world@v.co) for v in model.data.vertices])
    return result

def oriented(p, t):
    a,b,c=(p[t[:,i],:2] for i in range(3))
    return (b[:,0]-a[:,0])*(c[:,1]-a[:,1]) - (b[:,1]-a[:,1])*(c[:,0]-a[:,0])

def extent(current, baseline):
    d = (current - baseline) * 100
    return [round(float(num),5) for num in (np.min(d[:,0]), np.max(d[:,0]),
            np.min(d[:,1]), np.max(d[:,1]), np.max(np.linalg.norm(d[:,:2],axis=1)))]

def inverse_transform(data, mat):
    inverse = np.array(mat.inverted())
    return data @ inverse[:3,:3].T + inverse[:3,3]

faces={n:np.array([tuple(p.vertices) for p in o.data.polygons]) for n,o in objects.items()}
report = {"file":Path(bpy.data.filepath).name,"curves":{},"body_error_px":{},"poses":{}}
baseline=root/"locked_v012.npz"
if args.mode == "reference":
    storage = {}
else:
    storage = np.load(baseline)

sweep = {"fire":(fire,13,4), "idle":(idle,97,2), "lift_review":(review,49,2)}
for label,(action,last,divisions) in sweep.items():
    rig.animation_data.action = action
    scene.frame_set(1)
    p0 = points()
    d0 = rig.pose.bones["pelvis"].matrix.copy()
    pelvis_rest = {n:inverse_transform(p0[n],rig.pose.bones["pelvis"].matrix) for n in skirts}
    base_area={n:oriented(p0[n],faces[n]) for n in objects}
    assert all(min(ratios)>0 for ratios in base_area.values())
    samples=[]
    min_ratios={}
    failures=[]
    motion={}
    normalization={}
    right_slip=0
    feet=0
    seam=0
    skirt_end=0
    def barycentric(n, xy):
        for idx,row in enumerate(faces[n]):
            a,b,c=p0[n][row,:2]
            weights=np.linalg.solve(np.column_stack((b-a,c-a)),xy-a)
            tri=(1-weights[0]-weights[1],*weights)
            if min(tri)>=-1e-7:
                return (row, np.array(tri))
        return None
    pins=[]
    for name in ("skirt_front","skirt_lace","skirt_edge"):
        for index,w in enumerate(objects[name]["right_contact_coefficients"]):
            if w < .87:
                continue
            hit=barycentric("leg_right",p0[name][index,:2])
            if hit is not None:
                pins.append((name,index,*hit))
    tab=objects["skirt_back"].vertex_groups.get("skirt_gap_tab")
    tab_indices=[v.index for v in objects["skirt_back"].data.vertices
                 if tab and any(w.group==tab.index and w.weight>.35 for w in v.groups)]
    assert args.mode=="reference" or tab_indices

    for sample in range((last-1)*divisions+1):
        frame=1+sample//divisions
        scene.frame_set(frame,subframe=(sample%divisions)/divisions)
        p=points()
        samples.append(np.concatenate([p[n] for n in body]))
        if args.mode=="reference":
            continue
        for n in objects:
            ratio=float(np.min(oriented(p[n],faces[n])/base_area[n]))
            min_ratios[n]=min(ratio,min_ratios.get(n,1.))
            if ratio <= 0:
                failures.append([sample, n, ratio])
        if frame == last or (label=="fire" and frame==12 and sample % divisions==0):
            error=max(float(np.max(np.linalg.norm(p[n]-p0[n],axis=1))) for n in skirts) *100
            if frame==last:
                seam=error
            else:
                skirt_end=error
        if label != "lift_review":
            feet=max(feet,max(np.max(np.linalg.norm(p[n]-p0[n],axis=1)) for n in ("shoe_left","shoe_right"))*100)
        for n,i,row,w in pins:
            right_slip=max(right_slip,float(np.linalg.norm(p[n][i,:2]-w @ p["leg_right"][row,:2]))*100)
        if label=="fire" and sample % divisions == 0:
            now=rig.pose.bones["pelvis"].matrix.copy() @ d0.inverted()
            scale=np.array(((.01,0,0),(0,-.01,9.41),(0,0,1)))
            planar=np.array(((now[0][0],now[0][1],now[0][3]),(now[1][0],now[1][1],now[1][3]),(0,0,1)))
            normalization[str(frame)]=(np.linalg.inv(scale) @ planar @ scale).tolist()
            sections={n:extent(inverse_transform(p[n],rig.pose.bones["pelvis"].matrix),pelvis_rest[n])
                      for n in skirts}
            if tab_indices:
                tab_motion=sections["skirt_back_gap"]=extent(
                    inverse_transform(p["skirt_back"],rig.pose.bones["pelvis"].matrix)[tab_indices],
                    pelvis_rest["skirt_back"][tab_indices])
            motion[str(frame)]=sections

    report["curves"][label]=locked_curve_key(action)
    if args.mode=="reference":
        storage[label]=np.array(samples)
    else:
        locked=np.array(samples)
        assert locked.shape==storage[label].shape
        error=float(np.max(np.linalg.norm(locked-storage[label],axis=2))*100)
        report["body_error_px"][label]={"samples":len(samples),"max":error}
        report["poses"][label]={"foot_max_px":float(feet),"seam_max_px":seam,
                                "frame_12_skirt_error_px":skirt_end,"contact_max_px":right_slip,
                                "contact_samples":len(pins),"all_triangle_min_ratio":min_ratios,
                                "inversions":failures,"per_frame_pelvis_relative_extents_px":motion, "from_rest_image_affine":normalization}

if args.mode=="reference":
    np.savez_compressed(baseline,**storage)
else:
    reference=json.loads((root/"reference_native.json").read_text(encoding="utf8"))
    assert reference["curves"]==report["curves"], (reference["curves"],report["curves"])
(root/f"{args.mode}_native.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
if args.mode!="reference":
    for label,item in report["poses"].items():
        print(label,"BODY",report["body_error_px"][label],"FOOT",item["foot_max_px"],"SEAM",item["seam_max_px"],
              "CONTACT",item["contact_max_px"],"MIN",min(item["all_triangle_min_ratio"].items(),key=lambda s:s[1]),
              "FLIP",item["inversions"][:8])

if args.mode=="final":
    assert len(objects)==27 and len(rig.data.bones)==83
    new_controls={b.name for b in rig.pose.bones if b.name.startswith("cloth_")}
    assert len(new_controls)==36 and scene["褶骨数量"]==36
    for action in (fire,idle,review):
        channels={name:[] for name in new_controls}
        for curve in action.fcurves:
            if not curve.data_path.startswith('pose.bones["cloth_'): continue
            name=curve.data_path.split('"')[1]
            field=curve.data_path.split("].")[-1]
            assert field in {"location","rotation_euler"}
            channels[name].append([key.co.y for key in curve.keyframe_points])
        assert all(any(max(values)-min(values)>1e-4 for values in each) for each in channels.values())
    assert scene["前衬贴图模型"]=="gpt-image-2"
    pelvis_material=objects["pelvis"].active_material.node_tree
    assert not pelvis_material.animation_data and sum(n.type=="TEX_IMAGE" for n in pelvis_material.nodes)==2
    depth_order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
    actual_depths=[objects[n].location.z for n in depth_order]
    assert actual_depths==sorted(set(actual_depths))
    for label,item in report["poses"].items():
        assert not item["inversions"] and item["foot_max_px"] < 0.001 and item["seam_max_px"] < 0.001
        assert report["body_error_px"][label]["max"]<0.001
    fire_review=report["poses"]["fire"]
    assert fire_review["contact_max_px"]<1.0 and fire_review["frame_12_skirt_error_px"]<0.001
    assert fire_review["per_frame_pelvis_relative_extents_px"]["5"]["skirt_back_gap"][3]>15
    assert min(v for pose in report["poses"].values() for v in pose["all_triangle_min_ratio"].values()) >= .09
    for layer in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge"):
        ob=objects[layer]
        assert not ob.data.shape_keys
        controls=sum(grp.name.startswith("cloth_") for grp in ob.vertex_groups)
        assert controls >= (3 if layer=="skirt_edge" else 6), (layer,controls)
    for bone in rig.pose.bones:
        if bone.name.startswith("cloth_") and bone.name.endswith("_hem"):
            assert bone.parent and abs(bone.bone.length)>0.1 and bone.bone.use_connect
    assert all(len(o.modifiers)==1 and o.modifiers[0].type=="ARMATURE" for o in objects.values())
    for obj in objects.values():
        tex=[n.image for n in obj.active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
        assert tex and all(image.packed_file for image in tex)
if args.render:
    target=root/f"{args.mode}_renders"
    target.mkdir(exist_ok=True)
    masks=target/"layers"
    masks.mkdir(exist_ok=True)
    rig.animation_data.action = fire
    for n in range(1,14):
        scene.frame_set(n)
        scene.render.filepath=str(target/f"frame_{n:02}.png")
        bpy.ops.render.render(write_still=True)
    previous={obj.name:obj.hide_render for obj in meshes}
    solo=("skirt_back","skirt_lace_back","skirt_lace","skirt_front","skirt_edge","leg_right","torso")
    for name in solo:
        if name not in objects:
            continue
        for obj in meshes:
            obj.hide_render = obj != objects[name]
        for n in (1,2,4,6,8,10,13):
            scene.frame_set(n)
            scene.render.filepath=str(masks/f"{name}_{n:02}.png")
            bpy.ops.render.render(write_still=True)
    for obj in meshes:
        obj.hide_render=previous[obj.name]
    if "skirt_lace_back" in objects:
        objects["skirt_lace_back"].hide_render=True
        for n in (1,6):
            scene.frame_set(n)
            scene.render.filepath=str(masks/f"no_lace_back_{n:02}.png")
            bpy.ops.render.render(write_still=True)
        objects["skirt_lace_back"].hide_render=False

