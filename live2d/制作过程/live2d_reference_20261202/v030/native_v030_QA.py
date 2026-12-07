import bpy,hashlib,json
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
src=out/"v029_更换头发前母版.blend"
dst=root/"live2d_reference_puppet_v030.blend"
edit={"hair_front","hair_back","hair_fringe"}
uses="live2d_reference_atlas_v030.png"
def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def inspect(path,check=False):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    s.frame_set(1)
    parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    records={}
    for k,o in parts.items():
        m=o.data
        records[k]=fingerprint([[list(v.co) for v in m.vertices],[list(f.vertices) for f in m.polygons],
            [[list(p.uv) for p in l.data] for l in m.uv_layers],
            [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],
            [[n.name,n.type] for mat in m.materials for n in mat.node_tree.nodes],
            [list(row) for row in o.matrix_world],
            [(md.type,md.object.name if md.type=="ARMATURE" else None) for md in o.modifiers]])
    basic={key:[] for key in parts if key not in edit}
    aug={key:[] for key in parts if key in edit}
    w,h=s.render.resolution_x,s.render.resolution_y
    for i in range(4,53):
        s.frame_set(i//4,subframe=i%4/4.)
        dg=bpy.context.evaluated_depsgraph_get()
        for k,o in parts.items():
            evaluated=o.evaluated_get(dg)
            coords=[evaluated.matrix_world@v.co for v in evaluated.data.vertices]
            if k in aug:
                vectors=[world_to_camera_view(s,s.camera,v) for v in coords]
                aug[k].append([(v.x*w,(1-v.y)*h) for v in vectors])
            else:
                basic[k].append([tuple(v) for v in coords])
    actions={a.name:fingerprint([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points])
             for f in a.fcurves]) for a in bpy.data.actions}
    bones={b.name:(b.parent.name if b.parent else None,[list(r) for r in b.matrix_local]) for b in rig.data.bones}
    stats={}
    if check:
        assert (s.frame_start,s.frame_end)==(1,12)
        tex=bpy.data.images[uses]
        assert tex.packed_file and tuple(tex.size)==(1024,1024)
        assert hashlib.sha256(bytes(tex.packed_file.data)).hexdigest()==hashlib.sha256((root/uses).read_bytes()).hexdigest()
        for k,frames in aug.items():
            z=parts[k]
            assert len(z.modifiers)==1 and z.modifiers[0].type=="ARMATURE" and z.modifiers[0].object==rig
            uv=z.data.uv_layers.active.data
            assert all(x.uv.x>0 and x.uv.x<1 and x.uv.y>0 and x.uv.y<1 for x in uv)
            assert not z.data.shape_keys and not z.animation_data
            assert all(abs(sum(x.weight for x in v.groups)-1.)<1.e-5 for v in z.data.vertices)
            z.data.calc_loop_triangles()
            tri=np.asarray([list(q.vertices) for q in z.data.loop_triangles])
            arr=np.asarray(frames)
            p=arr[:,tri,:]
            a,b=p[:,:,1]-p[:,:,0],p[:,:,2]-p[:,:,0]
            area=a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0]
            assert np.all(area/area[0]>.4),k
            assert np.max(np.abs(arr[-1]-arr[0]))<.0005,k
            stats[k]={"vertices":len(z.data.vertices),"min_area_ratio":float(np.min(area/area[0])),"frames":len(arr)}
    return {"records":records,"basic":{k:fingerprint(v) for k,v in basic.items()},
            "actions":actions,"bones":bones,"stats":stats}
a=inspect(src)
b=inspect(dst,True)
assert set(b["records"])-set(a["records"])=={"hair_fringe"}
assert all(b["records"][k]==v for k,v in a["records"].items() if k not in edit)
assert a["basic"]==b["basic"] and a["actions"]==b["actions"] and a["bones"]==b["bones"]
r={"nonhair_same":True,"motion_same":True,"bone_layout_same":True,"hair_stats":b["stats"]}
(out/"native_v030_QA.json").write_text(json.dumps(r,indent=2),"utf8")
print(json.dumps(r))

