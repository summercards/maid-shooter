"""Check independent effect gates and opening frames in each orthographic pose."""
from pathlib import Path
import bpy,json
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks'
s=bpy.context.scene;r=s['CharacterRig'];fx=[o for o in s.objects if o.get('fx_type')]
report={}
for i,v in enumerate('LBR'):
    r['View']=i;tests={}
    for flash,case in [(0,0),(1,.22),(0,.9),(0,0)]:
        r.pose.bones['FX.Flash'].location.y=flash;r.pose.bones['FX.Case'].location.y=case;r.update_tag()
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        actual=sorted(o['fx_type'] for o in fx if len(o.evaluated_get(dg).data.vertices))
        expected=sorted((['Flash'] if flash else [])+(['Case'] if case else []));assert actual==expected,(v,actual,expected)
        assert all(o['view']==v for o in fx if len(o.evaluated_get(dg).data.vertices))
        tests[f'{flash}/{case}']=actual
        if flash:
            s.render.filepath=str(D/f'{v}_FX.png');bpy.ops.render.render(write_still=True)
    report[v]=tests
(D/'开火事件骨.json').write_text(json.dumps(report,indent=2))
