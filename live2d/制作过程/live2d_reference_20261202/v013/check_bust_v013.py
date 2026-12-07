from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
b=r.pose.bones["bust"]
samples=[]
for f in range(1,14):
    s.frame_set(f)
    p=b.bone.matrix_local.to_3x3()@b.location
    samples.append({"frame":f,"plane_local_px":list(p*100),"angle_deg":float(b.rotation_euler.z)*57.295779513})
base=json.loads((root/"v012_bust_channels.json").read_text("utf8"))
old=[x["plane_local_px"][1] for x in base]
new=[x["plane_local_px"][1] for x in samples]
rise_old=max(old)-min(old)
rise_new=max(new)-min(new)
assert rise_new/rise_old>=1.35 and rise_new/rise_old<1.9
assert new.index(max(new))==7 and new[0]==new[-1]==0.
out={"local_bust_range_v012_px":rise_old,"local_bust_range_v013_px":rise_new,
     "upstroke_peak_old_frame":1+old.index(max(old)),"upstroke_peak_new_frame":1+new.index(max(new)),"samples":samples}
(root/"bust_follow_through_v013.json").write_text(json.dumps(out,indent=2),encoding="utf8")
print(json.dumps({k:v for k,v in out.items() if k!="samples"}))
