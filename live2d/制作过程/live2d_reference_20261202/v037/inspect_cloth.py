import bpy
s=bpy.context.scene
r=next(o for o in s.objects if o.type=="ARMATURE")
for f in (1,11,18,28,34):
    s.frame_set(f)
    for n in ("pelvis","cloth_red_near_01_fold","cloth_red_near_01_hem","cloth_lace_near_01_fold","cloth_red_near_05_hem"):
        b=r.pose.bones[n]
        ml=b.bone.matrix_local.to_3x3()
        print(f,n,b.bone.use_local_location,[round(s,4) for s in b.location], [round(s,4) for s in b.head],[round(s,4) for s in b.tail],[round(s,4) for s in ml@b.location])
