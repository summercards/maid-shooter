from pathlib import Path

root=Path(__file__).resolve().parent
p=root/"stage_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('roll_left_edge(parts["skirt_front"], .46)','roll_left_edge(parts["skirt_front"], .57)')
s=s.replace('roll_left_edge(parts["skirt_lace"], .43)','roll_left_edge(parts["skirt_lace"], .50)')
marker='back = parts["skirt_back"]'
code='''def pack_lift_rasters(directory):
    sha = {}
    for key in ("leg_left","leg_right"):
        file = directory/f"{key}_lift.png"
        if not file.is_file():
            continue
        part = parts[key]
        nodes = part.active_material.node_tree
        source = next(n for n in nodes.nodes if n.type=="TEX_IMAGE")
        emission = next(n for n in nodes.nodes if n.type=="EMISSION")
        image = bpy.data.images.load(str(file),check_existing=False)
        image.name=f"{key}｜抬摆去旧阴影"
        image.alpha_mode="STRAIGHT"
        image.colorspace_settings.name="sRGB"
        assert tuple(image.size)==tuple(source.image.size), (file,tuple(image.size),tuple(source.image.size))
        image.pack()
        lift=nodes.nodes.new("ShaderNodeTexImage")
        lift.name="抬摆时的大腿原色贴图"
        lift.label=lift.name
        lift.image=image
        lift.interpolation=source.interpolation
        lift.extension=source.extension
        lift.location=(-520,-235)
        blend=nodes.nodes.new("ShaderNodeMixRGB")
        blend.name="裙摆抬起时淡出旧衬裙投影"
        blend.label=blend.name
        blend.location=(-262,232)
        nodes.links.new(source.outputs["Color"],blend.inputs[1])
        nodes.links.new(lift.outputs["Color"],blend.inputs[2])
        nodes.links.new(blend.outputs[0],emission.inputs["Color"])
        driver=blend.inputs[0].driver_add("default_value").driver
        driver.expression="min(1.0,max(0.0,(lift-0.03)/0.19))"
        var=driver.variables.new()
        var.name="lift"
        var.type="TRANSFORMS"
        target=var.targets[0]
        target.id=rig
        target.bone_target="skirt_lift_outer"
        target.transform_type="LOC_Y"
        target.transform_space="LOCAL_SPACE"
        sha[key]=hashlib.sha256(file.read_bytes()).hexdigest()
    if sha:
        scene["抬摆阴影贴图指纹"] = json.dumps(sha,sort_keys=True)
    return sha

if not args.draft:
    alternate=pack_lift_rasters(root/"lift_rasters")
    print("packed moving cast-shadow corrections", alternate)

'''
assert marker in s
s=s.replace(marker,code+marker,1)
p.write_text(s,encoding="utf8")
p=root/"inspect_v007.py"
s=p.read_text(encoding="utf-8-sig")
s=s.replace('''        tex=next(n.image for n in obj.active_material.node_tree.nodes if n.type=="TEX_IMAGE")
        assert tex.packed_file''','''        tex=[n.image for n in obj.active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
        assert tex and all(image.packed_file for image in tex)''')
p.write_text(s,encoding="utf8")
