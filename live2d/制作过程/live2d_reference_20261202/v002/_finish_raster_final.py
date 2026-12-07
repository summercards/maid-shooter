from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
s=s.replace('olive=(r-g<17)&(g-b>16)&(g>73)','olive=(r-g<17)&(g-b>16)&(g>73)&(r<212)')
key='move("skirt_back","leg_left",(xx>648)&(xx<769)&(yy>273)&(yy<372)&(r>158)&(g>105)&(r-b>22))'
s=s.replace(key,key+'''
# The deep burgundy rear lining occupies the inter-leg wedge and left turnback.
# Most of V1's pale/black spots came from unrelated front folds copied here.
rear_visible=polygon([(755,391),(767,352),(776,321),(787,316),(799,333),(809,359),
                     (822,379),(841,410),(813,421),(771,420)]) | (xx<659)
front_hem=(xx>657)&(yy<395)&~rear_visible
lace_color=(r>125)&(g>83)&(b>g-15)&(r-b<43)
move("skirt_back","skirt_lace",front_hem&lace_color)
move("skirt_back","skirt_front",front_hem)
move("skirt_back","skirt_edge",(xx>949)&(yy>347))
move("skirt_front","leg_right",polygon([(802,283),(839,293),(874,317),(913,339),(933,371),
    (928,389),(903,365),(863,340),(829,319),(811,312)])&(r>128)&(g<137)&(r-b>36))
move("gun","hand_near",polygon([(1159,280),(1171,282),(1184,293),(1204,291),(1207,306),(1185,313),
    (1176,310),(1167,302),(1159,296)]) & (r>215)&(g>156)&(b>133)&(r-b>15))
move("gun","torso",(xx<1064)&(yy>267))
''')
s=s.replace('owner[~active]=-1','''owner[~active]=-1
structure=np.ones((3,3),np.uint8)
# Specks disconnected from the skin's primary region inherit the closest
# actual neighbor so they cannot be lifted as stray fragments during posing.
for name in ("arm_near","leg_left","leg_right"):
    n=ix[name]
    lab,_=ndi.label((owner==n)&(matte>45),structure=structure)
    pop=np.bincount(lab.ravel())
    small=(lab!=0)&(pop[lab]<26)
    if name=="arm_near":
        near_foreign=small&(xx>1075)&(xx<1156)&(yy>228)&(yy<311)&(excess<36)
        owner[near_foreign]=ix["gun"]
        small&=~near_foreign
    outside=nearest((owner>=0)&(owner!=n)&(matte>45))
    owner[small] = owner[tuple(i[small] for i in outside)]
# Remove genuine green spill and olive leftovers that are not attached to
# either the full weapon or the independently masked holding hand.
gun_i=ix["gun"]
gun_region=owner==gun_i
parts,_=ndi.label(gun_region&(matte>28),structure=structure)
part_sizes=np.bincount(parts.ravel())
faint_floating=gun_region&(parts!=0)&(part_sizes[parts]<120)&olive_area&(
    ((excess>15)&(r<198)) | (((g-b)>14)&(r<172)))
matte[faint_floating]=0
active[faint_floating]=False
owner[faint_floating]=-1''')
s=s.replace('result=(candidate|closed)&allowed','''result=(candidate|closed)&allowed
    result &= ~((xx>=1110)&(xx<=1118)&(yy>260)&(yy<280))''')
p.write_text(s,encoding="utf-8")

