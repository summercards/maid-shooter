from pathlib import Path

root=Path(__file__).resolve().parent
p=root/"assemble_v007.py"
s=p.read_text(encoding="utf-8-sig").replace('hips=root/"hip/layers"','hips=root/"hip_refine_source_seam/layers"')
s=s.replace('for key in ("pelvis","leg_left","leg_right")',
            'for key in ("pelvis","leg_left","leg_right","skirt_lace","skirt_front")')
p.write_text(s,encoding="utf8")
p=root/"stage_v007.py"
s=p.read_text(encoding="utf-8-sig")
marker='lift_far_hem(back, .28, .05, "skirt_lift_outer")'
patch='''def roll_left_edge(obj, strength):
    key = obj.data.shape_keys.key_blocks["高抬版型"]
    refx,refy = obj["source_pivot"]
    profile = []
    locks = []
    for v in obj.data.vertices:
        x, y = refx+v.co.x*100, refy-v.co.y*100
        left_arc = smooth(x,641,690) * (1-smooth(x,742,797))
        local_uplift = left_arc*strength*max(0,y-201)
        profile.append(key.data[v.index].co.y-v.co.y + local_uplift*.01)
        locks.append(smooth(x,873,922))
    for v, shift in zip(obj.data.vertices,base["prevent_cloth_folds"](obj.data,profile,locks)):
        key.data[v.index].co.y = v.co.y+shift

roll_left_edge(parts["skirt_front"], .46)
roll_left_edge(parts["skirt_lace"], .43)
lift_far_hem(back, .34, .05, "skirt_lift_outer")'''
assert marker in s
s=s.replace(marker,patch)
s=s.replace('lift_far_hem(parts["skirt_lace_back"], .23, .10,', 'lift_far_hem(parts["skirt_lace_back"], .29, .10,')
s=s.replace('1, .89, .68, .38', '1, .91, .70, .38')
s=s.replace('.28, .69, .98, 1, .64', '.28, .72, 1, .93, .64')
s=s.replace('.28, .66, .96, 1, .72', '.28, .68, 1, .92, .72')
s=s.replace('(7,"浅衬裙跟上")','(6,"浅衬裙跟上")')
s=s.replace('scene["裙摆说明"] =','scene["参考来源"] = "参考视频第 15 帧附近作为起势，第 22 帧看提摆节拍，图 3 最接近第 39 帧。源片 24 帧每秒，零基编号。"\nscene["裙摆说明"] =')
p.write_text(s,encoding="utf8")
p=root/"present_v007.py"
s=p.read_text(encoding="utf-8-sig").replace('(7,"第 7 帧 · 浅衬裙跟上")','(6,"第 6 帧 · 浅衬裙跟上")').replace('("skirt_lace","浅色前衬",7)','("skirt_lace","浅色前衬",6)').replace('("skirt_lace_back","浅色后衬",7)','("skirt_lace_back","浅色后衬",6)')
p.write_text(s,encoding="utf8")
p=root/"inspect_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('    for obj in meshes:\n        obj.hide_render=previous[obj.name]\n','''    for obj in meshes:
        obj.hide_render=previous[obj.name]
    if "skirt_lace_back" in objects:
        objects["skirt_lace_back"].hide_render=True
        for n in (1,6):
            scene.frame_set(n)
            scene.render.filepath=str(masks/f"no_lace_back_{n:02}.png")
            bpy.ops.render.render(write_still=True)
        objects["skirt_lace_back"].hide_render=False
''')
p.write_text(s,encoding="utf8")
