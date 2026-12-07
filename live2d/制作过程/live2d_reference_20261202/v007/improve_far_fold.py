from pathlib import Path

root=Path(__file__).resolve().parent
p=root/"stage_v007.py"
s=p.read_text(encoding="utf-8-sig")
target='def translate(name, x, y, frame):'
insert='''def lift_far_hem(obj, left_weight, center_weight, control):
    # Let the swinging far edge lift while its seam behind the waist stays fixed.
    keys = obj.data.shape_keys
    if keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
        key = obj.shape_key_add(name="后摆抬掀", from_mix=False)
        driver = key.driver_add("value").driver
        driver.expression = "min(1.0,max(0.0,height/0.30))"
        variable = driver.variables.new()
        variable.name = "height"
        variable.type = "TRANSFORMS"
        target = variable.targets[0]
        target.id = rig
        target.bone_target = control
        target.transform_type = "LOC_Y"
        target.transform_space = "LOCAL_SPACE"
    else:
        key = keys.key_blocks["高抬版型"]
        driver = keys.animation_data.drivers[0].driver
        driver.variables[0].targets[0].bone_target = control
    refx, refy = obj["source_pivot"]
    seeds = []
    locks = []
    for v in obj.data.vertices:
        x, y = refx + v.co.x * 100, refy - v.co.y * 100
        left = 1-smooth(x, 711, 792)
        freedom = (1-smooth(x, 891, 923)) * (1-smooth(y, 404, 431))
        distance = max(0, y-228) * (left_weight*left + center_weight*(1-left)) * freedom
        seeds.append(distance * .01)
        locks.append(smooth(x, 885, 936))
    for vertex, shift in zip(obj.data.vertices, base["prevent_cloth_folds"](obj.data, seeds, locks)):
        key.data[vertex.index].co.y = vertex.co.y + shift
    obj["lift_control"] = control

lift_far_hem(back, .28, .05, "skirt_lift_outer")
if "skirt_lace_back" in parts:
    lift_far_hem(parts["skirt_lace_back"], .23, .10, "skirt_lift_inner")

# The inherited wide idle twist pinched the right bias tape around frame 37.
# Keep the idle cadence and bias tape attachment, soften just the skirt channels.
for curve in idle.fcurves:
    if curve.data_path.startswith(('pose.bones["skirt_', 'pose.bones["petticoat')) and "skirt_lift" not in curve.data_path:
        for k in curve.keyframe_points:
            k.co.y *= .54
            k.handle_left.y *= .54
            k.handle_right.y *= .54

'''
assert target in s
s=s.replace(target,insert+target,1)
p.write_text(s,encoding="utf8")

