import bpy,json
from pathlib import Path
s=bpy.context.scene
rig,=[o for o in s.objects if o.type=="ARMATURE"]
a=rig.animation_data.action
rows={}
for c in a.fcurves:
    path=c.data_path
    if ('裙' in path or 'skirt' in path or 'bows' in path or '蝴蝶' in path or '下摆' in path or '腰带' in path):
        rows[path+"@"+str(c.array_index)]=[float(c.evaluate(f)) for f in (1,10,11,12,13)]
data={"start":s.frame_start,"end":s.frame_end,"fps":s.render.fps,"action":a.name,
      "group_names":[g.name for g in a.groups],"bones":[b.name for b in rig.data.bones],"row_count":len(rows),"curves":rows,
      "markers":[(m.frame,m.name) for m in s.timeline_markers]}
root=Path(__file__).resolve().parent
(root/"endpoint_curves_v017.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps({k:v for k,v in data.items() if k not in {"curves","bones","group_names"}},ensure_ascii=False))

