from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding='utf-8')
s=s.replace('"skirt_back","arm_far","leg_left","leg_right","sock_left","sock_right","shoe_left","shoe_right",\n    "pelvis","torso",', '"skirt_back","arm_far","pelvis","leg_left","leg_right","sock_left","sock_right","shoe_left","shoe_right",\n    "torso",')
s=s.replace('for ignore in ("eye","brow","mouth"):\n    pass\n','')
s=s.replace('cover=','cover=')
start='owner[take] = majority[take]'
s=s.replace(start,start+'''
# Deliberate local seam ownership follows pigment and silhouette together.
upper_rim=(xx>1082)&(xx<1156)&(yy>225)&(yy<290)
prop_pink=(b>g+14)&(g<150)&(r>132)
prop_shade=(r<152)&(g<100)&(b>g-6)
move("arm_near","gun",upper_rim&(prop_pink|prop_shade))
olive=(r-g<17)&(g-b>16)&(g>73)
olive_area=(xx>1045)&(xx<1210)&(yy>283)&(yy<345)
move("arm_near","gun",olive&olive_area)
left_gun_shards=polygon([(1051,291),(1083,285),(1108,305),(1124,325),(1120,343),(1062,347)])
move("arm_near","gun",left_gun_shards&(r<127)&(g<95)&(b>g-8))
move("leg_right","skirt_back",(xx>772)&(xx<840)&(yy>=318)&(yy<412)&(r<120)&(g<85))
move("leg_right","skirt_front",polygon([(814,258),(854,252),(890,265),(930,300),(944,345),(939,397),
    (914,374),(885,343),(853,311),(820,288)]) &(r<157)&(g<119)&(b>g-13))
move("leg_right","skirt_lace",polygon([(815,268),(850,276),(878,292),(906,316),(925,344),(947,382),
    (939,393),(918,373),(896,350),(866,328),(839,313),(815,294)]) &(r>139)&(g>102)&(b>g-19)&(r-b<40))
move("leg_left","skirt_lace",polygon([(656,291),(677,265),(697,249),(718,237),(749,252),(774,275),
    (768,293),(747,286),(726,272),(702,276),(684,294),(661,331)]) &(r>134)&(g>103)&(b>g-22)&(r-b<32))
move("hair_back","hair_front",(xx>1107)&(yy<211))
move("hair_back","torso",(yy>197)&(xx<1064)&(r>208)&(b<r-16)&(g>b+3))
move("hair_bow","hair_back",(yy>194)&(r>144)&(g>91))
# Repair the projection of the white binding so it has a cloth-colored
# backing, instead of stealing pale islands from the adjacent leg.
move("skirt_back","leg_right",(xx>826)&(xx<955)&(yy>276)&(yy<406)&(r>152)&(g>94)&(r-b>24))
move("skirt_back","leg_left",(xx>648)&(xx<769)&(yy>273)&(yy<372)&(r>158)&(g>105)&(r-b>22))
''')
s=s.replace('covered[ghost]*=np.clip((115-excess[ghost])/57,0,1)','covered[ghost]*=np.clip((115-excess[ghost])/57,0,1)\ncovered[olive & olive_area]*=np.clip((r-g+16)[olive & olive_area]/32,0,1)')
s=s.replace('"arm_far":[(997,223),(1019,224),(1047,239),(1073,254),(1100,266),(1137,261),\n               (1173,256),(1209,249),(1242,246),(1250,254),(1234,269),(1195,275),\n               (1158,286),(1113,294),(1085,295),(1058,281),(1035,263),(1008,254)],',
'''"arm_far":[(997,223),(1019,224),(1053,240),(1082,252),(1105,254),(1129,243),(1173,239),
               (1209,241),(1242,243),(1250,254),(1234,270),(1195,273),(1164,263),(1132,261),
               (1111,280),(1087,291),(1058,281),(1035,263),(1008,253)],''')
s=s.replace('"skirt_back":[(653,273),(680,229),(745,203),(822,196),(890,224),(921,264),\n                  (944,335),(949,397),(922,413),(872,397),(823,404),(799,414),\n                  (763,407),(732,374),(686,359),(644,342)],',
'''"skirt_back":[(648,280),(680,233),(746,211),(822,202),(889,226),(920,271),
                  (942,337),(944,386),(921,405),(875,389),(823,408),(798,413),
                  (765,405),(732,374),(687,359),(650,341)],''')
s=s.replace('eligible=(uv[...,0]>789)&(uv[...,1]<450)&(R>G+24)&(R>B+17)','eligible=(uv[...,0]>789)&(uv[...,1]<450)&(R>G+36)&(R>B+25)&(G<85)&(B<115)')
s=s.replace('nearby &= wider','nearby &= wider')
s=s.replace('''    if part=="arm_far":
        hidden=update_arm_far(visible,hidden)''','''    if part=="arm_far":
        hidden=update_arm_far(visible,hidden)
    elif part=="gun":
        stock=rounded_shape([(1064,331),(1066,292),(1082,250),(1093,230),(1112,224),(1123,237),(1125,253),
                            (1103,285),(1092,314),(1087,333),(1075,337)])
        receiver=rounded_shape([(1082,227),(1116,213),(1157,210),(1193,210),(1241,216),(1274,230),(1263,253),
                               (1232,261),(1210,269),(1181,269),(1170,277),(1155,268),(1132,262),(1111,265),(1095,252)])
        grip=rounded_shape([(1169,250),(1184,253),(1191,270),(1195,291),(1188,307),(1176,294),(1170,271)])
        clip=rounded_shape([(1199,253),(1214,260),(1221,287),(1234,320),(1226,333),(1210,334),(1201,303)])
        hidden &= stock|receiver|grip|clip''')
# Do not enlarge the palm into elaborate cuff/trigger that belongs to the prop.
s=s.replace('    0\n','    0\n')
p.write_text(s,encoding='utf-8')

