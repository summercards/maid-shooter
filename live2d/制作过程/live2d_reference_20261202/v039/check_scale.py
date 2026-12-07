import bpy
s=bpy.context.scene
r=next(o for o in s.objects if o.type=="ARMATURE")
s.frame_set(28)
for tol in (1.0,1.004,1.006,1.008):
    for d in ("left","right"):
        a,b,f=[r.pose.bones[f"{k}_{d}"] for k in ("thigh","calf","foot")]
        b.bone.inherit_scale="NONE"
        a.scale.y=tol
        b.scale.y=tol
        bpy.context.view_layer.update()
        print("SCALE",tol,d,a.length/a.bone.length,b.length/b.bone.length,(b.tail-f.head).length*100)
