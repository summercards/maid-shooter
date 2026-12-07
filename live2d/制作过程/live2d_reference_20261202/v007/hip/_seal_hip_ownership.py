from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('source_cloth_outline=whole([(721,253),(734,250),(749,259),(770,266),(788,268),',
    'source_cloth_outline=whole([(710,258),(722,247),(734,250),(749,259),(770,266),(788,268),')
s=s.replace('(783,338),(774,335),(765,328),(756,315),(751,301),(741,289),(732,276)])',
    '(783,338),(774,335),(765,328),(756,315),(747,304),(735,286),(719,270)])')
s=s.replace('visible=cloth_pinned | (v6_pelvis_exposed&source_cloth_outline&(still[...,3]>229))',
    'visible=cloth_pinned | (v6_pelvis_exposed&source_cloth_outline&(still[...,3]>229))')
s=s.replace('    present=(layer[...,3]>=220)\n    trusted=hold&present',
    '    trusted=hold&~visible\n    start_holes=trusted&(layer[...,3]<220)')
s=s.replace('    upper[k]=dict(trusted_source_texels=int(trusted.sum()))',
    '    upper[k]=dict(trusted_source_texels=int(trusted.sum()),restored_original_alpha_px=int(start_holes.sum()))')
s=s.replace('extension=covered&(wides>.035)&~visible&(still[...,3]>229)',
'''leg_cover=(rgba["leg_left"][...,3]==255)|(rgba["leg_right"][...,3]==255)
extension=(covered|leg_cover)&(wides>.035)&~visible&(still[...,3]>229)''')
s=s.replace('''rgba["pelvis"]=pelvis

# Re-keep former original cloth ownership in the overlap so the layer can
# reveal as one material without replacing either leg's visible still pixels.
# V6 already kept the natural leg-shape cards. New below-y408 alpha is absent.
order=list(rows)
order.remove("pelvis")
order.insert(order.index("leg_right")+1,"pelvis")''',
'''rgba["pelvis"]=pelvis
# Original compositing order: pending edges of the hidden sheet remain
# underneath thigh pixels that the source still already exposes. Retire
# predecessor thigh masks only where the original dress fully covers them.
for k in ("leg_left","leg_right"):
    layer=rgba[k]
    old_hidden=(layer[...,3]>0)&covered&extension&(wides>.92)&(Y<339)
    prior_guard=visible&~covered
    old_top=(layer[...,3]>0)&(Y>=203)&(Y<296)&covered
    corner=(X<686)&(Y<265) if k=="leg_left" else (X>899)&(Y<295)
    old_corner=old_top&corner
    remove=(old_hidden|prior_guard|old_corner)&(Y<408)
    upper[k]["retired_hidden_original_underlap_px"]=int(old_hidden.sum())
    upper[k]["retired_hidden_corner_px"]=int(old_corner.sum())
    layer[remove]=0
order=list(rows)''')
s=s.replace('q["material_role"]="Original visible still RGB; high-lift donor goes only behind opaque static clothing."',
    'q["material_role"]="Original visible still RGB, with registered Fig 3 donor behind opaque static clothes or thighs."')
s=s.replace('part_visible=visible&~covered',
    'part_visible=visible&~covered\nadd_visible=extension&~(covered|leg_cover)')
s=s.replace('"added_cloth_outside_opaque_cover":int((extension&~covered).sum()),',
    '"added_cloth_outside_opaque_cover":int(add_visible.sum()),')
s=s.replace('for k in ("skirt_back","leg_left","leg_right","pelvis"):', 'for k in ("skirt_back","pelvis","leg_left","leg_right"):')
p.write_text(s,encoding="utf-8")

