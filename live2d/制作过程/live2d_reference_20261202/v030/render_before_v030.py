import bpy
from pathlib import Path
out=Path(__file__).resolve().parent
directory=out/"before"
directory.mkdir(exist_ok=True)
s=bpy.context.scene
def shot(name,f):
    s.frame_set(f)
    s.render.filepath=str(directory/f"{name}_{f:02d}.png")
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    shot("frame",f)
objs=[a for a in s.objects if a.type=="MESH"]
prior={a:a.hide_render for a in objs}
for key in ("hair_back","hair_front","face","hair_bow"):
    for a in objs:
        a.hide_render=a.get("layer_id")!=key
    shot(key,1)
for a,k in prior.items():
    a.hide_render=k


