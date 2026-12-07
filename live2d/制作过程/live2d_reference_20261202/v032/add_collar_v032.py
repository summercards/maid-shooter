from pathlib import Path
o=Path(__file__).resolve().parent
p=o/"split_head_v032.py"
code=p.read_text("utf-8")
code=code.replace("isolated=(~largest((~occupied)&(alpha>.005)))&(~occupied)&(alpha>.005)&(~bow)",
"""isolated=(~largest((~occupied)&(alpha>.005)))&(~occupied)&(alpha>.005)&(~bow)
# Crown flyaways at the top move with the rear/crown plate.
isolated[:195]=False""")
p.write_text(code,"utf-8")
p=o/"build_v032.py"
code=p.read_text("utf-8")
code=code.replace("""# XY projected in the main camera. All five layers are farther from camera
# than the far arm, torso, neck and near shoulder in this scene.""",
"""# Project the head into camera XY. The fitted head is in front of the
# hidden neck completion and behind the drawn upper back and near shoulder.""")
node_script='''
# The V029 torso includes extra painted area under the original head.
# Keep that original torso layer as backing and bring forward only the visible
# upper back/collar that should cover low hair tips.
torso=parts["torso"]
collar=torso.copy()
collar.name="07b｜身体｜肩背领口前景"
collar.data=torso.data.copy()
collar.data.name="肩背原片｜领口遮挡"
collar["layer_id"]="head_occlusion_collar"
torso.users_collection[0].objects.link(collar)
collar.location.z=.195
mapped=collar.data.uv_layers.new(name="领口投影",do_init=False)
cut_pixels=[camera_pixel(torso.matrix_world@v.co) for v in torso.data.vertices]
mapped.data.foreach_set("uv",[float(c) for loop in collar.data.loops for c in cut_pixels[loop.vertex_index]])
collar_mat=torso.data.materials[0].copy()
collar_mat.name="V032｜肩背领口原图遮挡"
collar.data.materials[0]=collar_mat
nodes=collar_mat.node_tree.nodes
links=collar_mat.node_tree.links

def set_input(socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        links.new(value,socket)
    else:
        socket.default_value=value

def scalar(operation,first,second):
    node=nodes.new("ShaderNodeMath")
    node.operation=operation
    set_input(node.inputs[0],first)
    set_input(node.inputs[1],second)
    return node.outputs[0]

def smooth_mask(value,lower,upper,low=0,high=1):
    node=nodes.new("ShaderNodeMapRange")
    node.interpolation_type="SMOOTHSTEP"
    node.clamp=True
    for socket,val in zip(node.inputs,(value,lower,upper,low,high)):
        set_input(socket,val)
    return node.outputs[0]

coordinates=nodes.new("ShaderNodeUVMap")
coordinates.uv_map=mapped.name
coordinate_components=nodes.new("ShaderNodeSeparateXYZ")
links.new(coordinates.outputs["UV"],coordinate_components.inputs["Vector"])
px,py=coordinate_components.outputs["X"],coordinate_components.outputs["Y"]
segments=((947.,199.5),(963.,199.0),(979.,203.0),(995.,208.7),(1009.,208.5),
          (1021.,209.0),(1033.,217.0),(1046.,228.0))
y_boundary=segments[0][1]
for (x0,y0),(x1,y1) in zip(segments[:-1],segments[1:]):
    ramp=nodes.new("ShaderNodeMapRange")
    ramp.clamp=True
    for sck,val in zip(ramp.inputs,(px,x0,x1,0,y1-y0)):
        set_input(sck,val)
    y_boundary=scalar("ADD",y_boundary,ramp.outputs[0])
across=scalar("SUBTRACT",py,y_boundary)
upper=smooth_mask(across,-.5,1.2)
left=smooth_mask(px,946,958)
right=smooth_mask(px,1033,1051,1,0)
bottom=smooth_mask(py,236,242,1,0)
mask=scalar("MULTIPLY",scalar("MULTIPLY",upper,left),scalar("MULTIPLY",right,bottom))
mix=next(node for node in nodes if node.type=="MIX_SHADER")
original_alpha=mix.inputs[0].links[0].from_socket
gate=scalar("MULTIPLY",original_alpha,mask)
links.new(gate,mix.inputs[0])
collar["用途"]="只用原躯干贴图绘制领口和肩背的前景，后发从领口后方经过。"
'''
code=code.replace('scene.name="Live2D｜背面射击循环 v032"',node_script+'\nscene.name="Live2D｜背面射击循环 v032"')
p.write_text(code,"utf-8")
p=o/"qa_v032.py"
code=p.read_text("utf-8").replace('and not k.startswith(("head_v032_","v029_"))',
                                 'and not k.startswith(("head_v032_","v029_","head_occlusion_"))')
code=code.replace('body_min=min(v.z for k in ("arm_near",) for v in all_body[k])',
                  '''collar=evaluated(meshes["head_occlusion_collar"],deps)
        body_min=min(v.z for v in (collar+all_body["arm_near"]))''')
code=code.replace('assert all(v.groups for v in obj.data.vertices)',
'''assert all(v.groups for v in obj.data.vertices)
        assert all(n.uv_map in obj.data.uv_layers for n in obj.data.materials[0].node_tree.nodes if n.type=="UVMAP")''')
p.write_text(code,"utf-8")
p=o/"compare_v032.py"
code=p.read_text("utf-8").replace("box=(912,56,1190,282)","box=(890,30,1190,282)")
code=code.replace('return Image.open(path/f"{label}_{i:02d}.png").convert("RGB")',
'''source=Image.open(path/f"{label}_{i:02d}.png").convert("RGBA")
    background=Image.new("RGBA",source.size,(60,62,65,255))
    background.alpha_composite(source)
    return background.convert("RGB")''')
p.write_text(code,"utf-8")
