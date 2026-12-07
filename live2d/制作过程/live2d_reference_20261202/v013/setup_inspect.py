from pathlib import Path
root=Path(__file__).resolve().parent
s=(root.parent/"v010/inspect_v010.py").read_text("utf-8-sig")
s=s.replace('baseline=root.parent/"v008/locked_v007.npz"','baseline=root/"locked_v012.npz"')
s=s.replace('(root.parent/"v008/reference_native.json")','(root/"reference_native.json")')
s=s.replace('n not in skirts and n != "pelvis"','n not in skirts and n not in {"pelvis","torso"}')
s=s.replace('if curve.data_path.startswith(\'pose.bones["cloth_\'): continue','if curve.data_path.startswith((\'pose.bones["cloth_\',\'pose.bones["bust"]\')): continue')
s=s.replace('sum(n.type=="TEX_IMAGE" for n in pelvis_material.nodes)==1','sum(n.type=="TEX_IMAGE" for n in pelvis_material.nodes)==2')
s=s.replace('solo=("skirt_back","skirt_lace_back","skirt_lace","skirt_front","pelvis","skirt_edge")',
            'solo=("skirt_back","skirt_lace_back","skirt_lace","skirt_front","skirt_edge","leg_right","torso")')
s=s.replace('for n in (1,4,5,6,7,9,13):','for n in (1,2,4,6,8,10,13):')
p=root/"inspect_v013.py"
p.write_text(s,encoding="utf8")
