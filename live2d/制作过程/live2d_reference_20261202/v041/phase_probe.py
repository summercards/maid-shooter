from pathlib import Path
p=Path(__file__).with_name("verify_v041.py")
s=p.read_text("utf-8").replace('("037","040")','("040","041")').replace('version=="040"','version=="041"')
s=s.replace('poses={}\\nfixed={}', 'poses={}\\nfixed={}')
s=s.replace('poses={}\nfixed={}',"""poses={}
fixed={}
phase={}
rig=next(o for o in scene.objects if o.type=="ARMATURE")
p=rig.pose.bones""")
s=s.replace('    poses[index]={k:[p[:] for p in v[k]] for k in target}', '''    poses[index]={k:[vv[:] for vv in v[k]] for k in target}
    phase[index]={name:941.-100*(rig.matrix_world@(getattr(p[bone],attr))).y for name,bone,attr in (
        ("shoulder","arm_upper_near","head"),("pelvis","waist_bow_knot","head"),
        ("red_near","cloth_red_near_01_hem","tail"),("lace_near","cloth_lace_near_01_hem","tail"),
        ("red_near2","cloth_red_near_02_hem","tail"),("lace_near2","cloth_lace_near_02_hem","tail"),
    )}''')
s=s.replace('"min_area_ratio":min_area', '"phase":phase,"min_area_ratio":min_area')
p.write_text(s,"utf-8")
