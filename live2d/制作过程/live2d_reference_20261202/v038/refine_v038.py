from pathlib import Path
p=Path(__file__).with_name("build_v038.py")
s=p.read_text("utf-8").replace("height_scale=.36","height_scale=.24")
s=s.replace('hip_track.update()', '''hip_track.update()
# The lower pelvis travel also needs less independent hem translation. This
# keeps the edge and its lining together during the smaller knee bend.
for fc in bag.fcurves:
    if not fc.data_path.endswith(".location"):
        continue
    if not any(token in fc.data_path for token in ('["cloth_', '["crest_', '["lace_return_')):
        continue
    for p in fc.keyframe_points:
        values=(p.co.y,p.handle_left.y,p.handle_right.y)
        p.co.y=values[0]*.57
        p.handle_left.y=values[1]*.57
        p.handle_right.y=values[2]*.57
    fc.update()

# Smooth the thigh-following weights locally on the narrow skirt trim. Its
# adjacent tiny triangles previously pulled by different amounts at the knee.
edge=next(o for o in scene.objects if o.get("layer_id")=="skirt_edge")
thigh_group=edge.vertex_groups["thigh_right"]
pelvis_group=edge.vertex_groups["pelvis"]
for vertex in edge.data.vertices:
    x,y,z=edge.matrix_world@vertex.co
    dist=math.hypot((x-9.557)/.26,(y-5.605)/.24)
    t=min(1,max(0,(dist-.42)/.58))
    fraction=1-t*t*(3-2*t)
    if fraction<=.001:
        continue
    weights={g.group:g.weight for g in vertex.groups}
    old=weights.get(thigh_group.index,0)
    new=old+(.047-old)*fraction
    parent=weights.get(pelvis_group.index,0)+old-new
    assert parent>0
    thigh_group.add([vertex.index],new,"REPLACE")
    pelvis_group.add([vertex.index],parent,"REPLACE")''')
p.write_text(s,"utf-8")
