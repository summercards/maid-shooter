from pathlib import Path
root=Path(__file__).resolve().parent
s=(root.parent/"v012/verify_v012.py").read_text("utf-8-sig")
s=s.replace('baseline_v011.json','baseline_v013.json').replace('native_qa_v012.json','native_qa_v014.json').replace('structural_identity_with_v011','structural_identity_with_v013')
s=s.replace('for name in ("pelvis","leg_left","leg_right"):',
            'for name in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge","leg_right"):')
s=s.replace('for f in (1,6,10):','for f in (1,3,4,6,8,10):')
target='report={"structural_identity_with_v013"'
extra='''order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
depths=[parts[k].location.z for k in order]
assert depths==sorted(set(depths))
for name in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back"):
    ob=parts[name]
    image,=[n.image for n in ob.active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert image.packed_file and not ob.data.shape_keys and ob.modifiers[0].type=="ARMATURE"
for layer in ("skirt_lace","skirt_lace_back","skirt_front","skirt_back"):
    obj=parts[layer]
    obj.hide_render=True
    for f in (3,4,6):
        render(f"without_{layer}_{f:02}",f)
    obj.hide_render=False
'''
assert target in s
(root/"verify_v014.py").write_text(s.replace(target,extra+target),encoding="utf8")
