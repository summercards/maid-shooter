import bpy,json
s=bpy.context.scene
rig=next(o for o in s.objects if o.type=="ARMATURE")
print(json.dumps({"rig_count":len([o for o in s.objects if o.type=="ARMATURE"]),
 "collections":[(c.name,[b.name for b in c.bones]) for c in rig.data.collections_all],
 "action":rig.animation_data.action.name,
 "recent":[(b.name,[c.name for c in b.collections]) for b in list(rig.data.bones)[-20:]]},ensure_ascii=True))
