from pathlib import Path
p=Path(__file__).with_name("build_v037.py")
s=p.read_text("utf-8")
s=s.replace('cloth="待机｜裙摆与衬裙"', '''cloth="待机｜裙摆与衬裙"
# Allow a small independent hem drift in the idle rig. The rest transforms
# remain identical and the firing scene keeps its original connected chain.
view_layer=bpy.context.view_layer
original_active=view_layer.objects.active
selected=[o for o in bpy.context.selected_objects]
rig.select_set(True)
view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="EDIT")
for edit_bone in rig.data.edit_bones:
    if edit_bone.name.startswith(("cloth_red_","cloth_lace_")) and edit_bone.name.endswith("_hem"):
        edit_bone.use_connect=False
bpy.ops.object.mode_set(mode="OBJECT")
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in selected:
    o.select_set(True)
view_layer.objects.active=original_active
poses=rig.pose.bones''')
s=s.replace('    d=(1.3 if k.startswith("red") else 2.8)+(1.5 if k.endswith("far") else 0)\n    left=ref("hem_near_left",t,d).y-ref("waist",t,d).y\n    right=ref("hem_near_right",t,d).y-ref("waist",t,d).y\n    return ((1-side)*left+side*right)*(.62 if k.endswith("near") else .30)',
'''    d=(0.65 if k.startswith("red") else 1.15)+(1.2 if k.endswith("far") else 0)
    left=ref("hem_near_left",t,d).y-hip(t)[1]
    right=ref("hem_near_right",t,d).y-hip(t)[1]
    return ((1-side)**1.58*left+side**1.15*right)*(.92 if k.endswith("near") else .36)''')
s=s.replace(' .25*falling(t,k,i,n)', ' (.45-.17*s)*falling(t,k,i,n)')
s=s.replace(' .67*falling(t,k,i,n)', ' (.47+.06*s)*falling(t,k,i,n)')
s=s.replace('("crest_red_near",.34),("crest_lace_near",.36),("crest_red_far",.22)', '("crest_red_near",.29),("crest_lace_near",.30),("crest_red_far",.21)')
s=s.replace('influence=.21 if n.startswith("top") else (.16 if n.startswith("mid") else .06)', 'influence=.29 if n.startswith("top") else (.23 if n.startswith("mid") else .10)')
s=s.replace('(12,"肩背高点"),(19,"裙摆回摆"),(30,"屈膝低点")','(11,"肩背高点"),(19,"裙摆余摆"),(28,"屈膝低点")')
p.write_text(s,"utf-8")
