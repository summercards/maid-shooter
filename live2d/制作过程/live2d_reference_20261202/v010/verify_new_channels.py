from pathlib import Path

root=Path(__file__).resolve().parent
p=root/"build_v010.py"
s=p.read_text("utf8")
old='    scene["layer_manifest_sha256"]=hashlib.sha256(args.manifest.read_bytes()).hexdigest()'
new=old+'''
    if rows["skirt_lace"].get("model"):
        scene["前衬贴图模型"]=rows["skirt_lace"]["model"]
        scene["前衬贴图指纹"]=hashlib.sha256(
            (args.manifest.parent/rows["skirt_lace"]["file"]).read_bytes()).hexdigest()
'''
assert old in s
p.write_text(s.replace(old,new),encoding="utf8")
p=root/"inspect_v010.py"
s=p.read_text("utf-8-sig")
anchor='    depth_order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")'
test='''    new_controls={b.name for b in rig.pose.bones if b.name.startswith("cloth_")}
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
    assert not pelvis_material.animation_data and sum(n.type=="TEX_IMAGE" for n in pelvis_material.nodes)==1
'''
assert anchor in s
p.write_text(s.replace(anchor,test+anchor),encoding="utf8")
