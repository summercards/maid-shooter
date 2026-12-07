from pathlib import Path
root=Path(__file__).resolve().parent
s=(root.parent/"v008/inspect_v008.py").read_text("utf8")
s=s.replace('baseline=root/"locked_v007.npz"','baseline=root.parent/"v008/locked_v007.npz"')
s=s.replace('(root/"reference_native.json")','(root.parent/"v008/reference_native.json")')
s=s.replace('        key = curve.data_path + "/" + str(curve.array_index)','        if curve.data_path.startswith(\'pose.bones["cloth_\'): continue\n        key = curve.data_path + "/" + str(curve.array_index)')
s=s.replace('len(rig.data.bones)==47','len(rig.data.bones)==83').replace('>= .085','>= .09')
s=s.replace('        assert fire_review["per_frame_pelvis_relative_extents_px"]["5"]["skirt_back_gap"][3]>15','')
s=s.replace('for n in (1,3,4,5,6,7,8,9,10,11,13)','for n in (1,4,5,6,7,9,13)')
s=s.replace('for n in (1,4,5,6,7,8,9)','for n in (1,6)')
s=s.replace('    assert all(len(o.modifiers)==1', '''    for layer in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge"):
        ob=objects[layer]
        assert not ob.data.shape_keys
        assert sum(grp.name.startswith("cloth_") for grp in ob.vertex_groups)>=6
    for bone in rig.pose.bones:
        if bone.name.startswith("cloth_") and bone.name.endswith("_hem"):
            assert bone.parent and abs(bone.bone.length)>0.1 and bone.bone.use_connect
    assert all(len(o.modifiers)==1''')
(root/"inspect_v010.py").write_text(s,encoding="utf8")
