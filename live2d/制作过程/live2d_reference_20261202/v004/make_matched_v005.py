from pathlib import Path

root=Path(__file__).resolve().parent
w=root/"matched"
w.mkdir(exist_ok=True)
s=(root/"build_puppet_v004.py").read_text("utf-8-sig")
def repl(a,b):
    global s
    if a not in s:
        raise ValueError(a)
    s=s.replace(a,b,1)
repl('live2d_reference_20261202/v004")','live2d_reference_20261202/v004/matched")')
repl('MANIFEST = WORK / "layers" / "layers.json"','MANIFEST = WORK.parent / "layers" / "layers.json"')
repl('TOPOLOGY = WORK / "topology.json"','TOPOLOGY = WORK.parent / "topology.json"')
repl('str(WORK / layer["file"])','str(WORK.parent / layer["file"])')
repl('(WORK/"flash_assets.json")','(WORK.parent/"flash_assets.json")')
repl('背面开枪循环 v004','背面开枪循环 v005')
repl('live2d_reference_20261202_v004','live2d_reference_20261202_v005')
repl('point((1291,236),height','point((1287,236),height')
repl('"skirt_front_r", "petticoat_l"', '"skirt_front_r", "skirt_back_l", "petticoat_l"')
# Larger rear-view weight transfer and lagged lift. Preserve the existing sole IK.
repl('    blouse=(0.0,-0.16,-0.55,-0.83,-0.61,0.26,0.84,0.46,-0.22,-0.30,-0.13,0.0,0.0)',
'''    blouse=(0.0,-0.16,-0.55,-0.83,-0.61,0.26,0.84,0.46,-0.22,-0.30,-0.13,0.0,0.0)
    rebound=(0.0,0.0,0.0,0.12,0.58,0.96,1.0,0.74,0.41,0.12,0.02,0.0,0.0)''')
repl('    for i,(kick, shell, lining, bow, chest_follow) in enumerate(zip(recoil,outer,inner,ribbon,blouse)):', 
     '    for i,(kick, shell, lining, bow, chest_follow, lift) in enumerate(zip(recoil,outer,inner,ribbon,blouse,rebound)):')

repl('set_plane_translation(rig.pose.bones["pelvis"],-0.021*kick,-0.039*max(kick,0),frame)',
     'set_plane_translation(rig.pose.bones["pelvis"],-0.102*kick-0.058*shell+0.073*lift,-0.107*max(kick,0)-0.016*max(shell,0),frame)')
repl('set_plane_translation(rig.pose.bones["chest"],-0.116*kick,-0.039*kick,frame)',
     'set_plane_translation(rig.pose.bones["chest"],-0.127*kick+0.013*lift,0.005*kick+0.142*lift,frame)')
repl('set_plane_translation(rig.pose.bones["bust"],-0.018*chest_follow,0.044*chest_follow,frame)',
     'set_plane_translation(rig.pose.bones["bust"],-0.026*chest_follow,0.059*chest_follow,frame)')
repl('set_plane_translation(rig.pose.bones["skirt_front_l"],-0.039*shell,0.052*shell,frame)',
     'set_plane_translation(rig.pose.bones["skirt_front_l"],-0.135*shell,0.108*shell,frame)')
repl('set_plane_translation(rig.pose.bones["skirt_front_c"],-0.026*shell,0.087*shell,frame)',
     'set_plane_translation(rig.pose.bones["skirt_front_c"],-0.068*shell,0.151*shell,frame)')
repl('set_plane_translation(rig.pose.bones["skirt_front_r"],-0.020*shell,0.039*shell,frame)',
     '''set_plane_translation(rig.pose.bones["skirt_front_r"],-0.046*shell,0.069*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_back_l"],-0.125*shell-0.035*lining,0.059*shell+0.025*lining,frame)''')
repl('set_plane_translation(rig.pose.bones["petticoat_l"],-0.032*lining,0.041*lining,frame)',
     'set_plane_translation(rig.pose.bones["petticoat_l"],-0.078*lining,0.083*lining,frame)')
repl('set_plane_translation(rig.pose.bones["petticoat_c"],-0.018*lining,0.068*lining,frame)',
     'set_plane_translation(rig.pose.bones["petticoat_c"],-0.037*lining,0.094*lining,frame)')
repl('set_plane_translation(rig.pose.bones["petticoat_r"],-0.012*lining,0.032*lining,frame)',
     'set_plane_translation(rig.pose.bones["petticoat_r"],-0.019*lining,0.041*lining,frame)')
repl('"pelvis":-0.62*kick, "chest":-0.80*kick, "neck":0.88*kick,',
     '"pelvis":-1.30*kick+0.95*lift, "chest":-0.63*kick+0.65*lift, "neck":0.88*kick+0.45*lift,')
repl('"head":-1.58*kick+1.08*bow,','"head":-1.58*kick+1.08*bow+1.1*lift,')
repl('"arm_upper_near":-4.3*kick, "arm_fore_near":7.4*kick,',
     '"arm_upper_near":-4.6*kick-0.74*lift, "arm_fore_near":7.6*kick+1.20*lift,')
repl('"skirt_front":-0.68*shell, "skirt_front_l":-7.1*shell,',
     '"skirt_front":-1.03*shell, "skirt_front_l":-12.2*shell,')
repl('"skirt_front_c":2.4*shell, "skirt_front_r":4.0*shell,',
     '"skirt_front_c":4.1*shell, "skirt_front_r":5.3*shell,')
repl('"petticoat":-0.44*lining, "petticoat_l":-5.1*lining,',
     '"petticoat":-0.70*lining, "petticoat_l":-7.7*lining,')
repl('"petticoat_c":1.9*lining, "petticoat_r":3.0*lining,',
     '"petticoat_c":3.1*lining, "petticoat_r":3.9*lining,')
repl('"skirt_back":-1.55*lining, "skirt_back_l":-4.4*lining,',
     '"skirt_back":-1.55*lining, "skirt_back_l":-6.5*shell-0.7*lining,')
repl('"bust":2.85*chest_follow,','"bust":3.95*chest_follow,')
# Clear translations introduced by this action when selecting the idle.
repl('"skirt_front_l", "skirt_front_c", "skirt_front_r", "petticoat_l", "petticoat_c", "petticoat_r"):', 
     '"skirt_front_l", "skirt_front_c", "skirt_front_r", "skirt_back_l", "petticoat_l", "petticoat_c", "petticoat_r"):')
(w/"build_matched.py").write_text(s,encoding="utf8")

v=(root/"verify_puppet_v004.py").read_text("utf-8-sig")
v=v.replace('ROOT.parent / "v003" if smoke else ROOT','ROOT.parent.parent / "v003" if smoke else ROOT.parent')
v=v.replace('背面开枪循环 v004','背面开枪循环 v005')
v=v.replace('blender_qa_v004.json','blender_qa_v005.json')
v=v.replace('assert min(elbow)<-11 and min(stock)<-15','assert min(elbow)<-22 and min(stock)<-30')
v=v.replace('assert max(cloth_motion["skirt_front"]) > 11 and max(cloth_motion["skirt_lace"]) > 7','assert max(cloth_motion["skirt_front"]) > 29 and max(cloth_motion["skirt_lace"]) > 17')
v=v.replace('assert min(bust)<-2 and max(bust)>2','assert min(bust)<-3.5 and max(bust)>3.5')
(w/"verify_matched.py").write_text(v,encoding="utf8")
(w/"pack_matched.py").write_text((root/"pack_puppet_v004.py").read_text("utf-8-sig"),encoding="utf8")

