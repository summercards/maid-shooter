from pathlib import Path
root=Path(__file__).resolve().parent
origin=root.parent/"v007/inspect_v007.py"
s=origin.read_text("utf8").replace('locked_body_v006.npz','locked_v007.npz')
s=s.replace('''        if curve.data_path.startswith(('pose.bones["skirt_', 'pose.bones["petticoat')):
            continue
''','')
s=s.replace('assert scene.name == "Live2D｜背面射击循环 v008"','assert scene.name.startswith("Live2D")')
s=s.replace('    assert all(len(o.modifiers)==1 and o.modifiers[0].type=="ARMATURE" for o in objects.values())',
'''    assert min(v for pose in report["poses"].values() for v in pose["all_triangle_min_ratio"].values()) >= .085
    assert all(len(o.modifiers)==1 and o.modifiers[0].type=="ARMATURE" for o in objects.values())''')
s=s.replace('(1,5,6,7,9,13)', '(1,3,4,5,6,7,8,9,10,11,13)')
s=s.replace('for n in (1,6):','for n in (1,4,5,6,7,8,9):')
(root/"inspect_v008.py").write_text(s,encoding="utf8")
stage=root/"build_v008.py"
s=stage.read_text("utf-8-sig").replace('src=old["source_pivot"]','src=list(old["source_pivot"])')
stage.write_text(s,encoding="utf8")
