from pathlib import Path
r=Path(__file__).resolve().parent/"stage_v007.py"
s=r.read_text(encoding="utf-8-sig")
s=s.replace('roll_left_edge(parts["skirt_front"], .57)','roll_left_edge(parts["skirt_front"], .48)')
s=s.replace('for key in ("leg_left","leg_right"):', 'for key in ("leg_left","leg_right","pelvis"):')
s=s.replace('        driver=blend.inputs[0].driver_add("default_value").driver',
'''        opacity=next(n for n in nodes.nodes if n.type=="MIX_SHADER")
        opacity_blend=nodes.nodes.new("ShaderNodeMix")
        opacity_blend.name="抬摆时显露原画裤口"
        opacity_blend.data_type="FLOAT"
        opacity_blend.location=(-235,-264)
        nodes.links.new(source.outputs["Alpha"],opacity_blend.inputs[2])
        nodes.links.new(lift.outputs["Alpha"],opacity_blend.inputs[3])
        nodes.links.new(opacity_blend.outputs[0],opacity.inputs[0])
        gate=nodes.nodes.new("ShaderNodeValue")
        gate.name="提摆渐显"
        gate.location=(-690,-242)
        nodes.links.new(gate.outputs[0],blend.inputs[0])
        nodes.links.new(gate.outputs[0],opacity_blend.inputs[0])
        driver=gate.outputs[0].driver_add("default_value").driver''')
r.write_text(s,encoding="utf8")
