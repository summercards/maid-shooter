from pathlib import Path
p=Path(__file__).with_name("split_head_v032.py")
s=p.read_text(encoding="utf-8")
s=s.replace('bow=cv2.dilate(np.uint8(bow),np.ones((3,3),np.uint8)).astype(bool)&(alpha>.03)','''
# Anti-alias the material edge before registration. Remove pink spill in the
# original ribbon matte while leaving its line work and interior pixels intact.
bow=cv2.morphologyEx(np.uint8(bow),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))).astype(bool)
bow=cv2.GaussianBlur(np.float32(bow),(0,0),1.7)>.47
bow=(bow&(alpha>.03))
''')
s=s.replace('fringe=polygon(far_front)&(~side)&(~skin)&(alpha>.02)','''
# The remaining detached strands on the right belong to the fringe.
far_flyaways=polygon([(1160,123),(1510,123),(1510,831),(1191,831),
                       (1154,756),(1150,676),(1182,525),(1223,336),(1224,228)])
front_face_edge=polygon([(1036,605),(1206,617),(1167,701),(1188,746),(1227,780),
                         (1238,1010),(964,1021),(955,947),(1002,790),(1030,738)])
skin=skin|(front_face_edge&warm&(~side)&(alpha>.02))
fringe=(polygon(far_front)|far_flyaways)&(~side)&(~skin)&(alpha>.02)
# Assign isolated boundary fragments to their adjacent material region.
occupied=skin|side|fringe
isolated=(~largest((~occupied)&(alpha>.005)))&(~occupied)&(alpha>.005)&(~bow)
if isolated.any():
    nearest_owner=distance_transform_edt(~occupied,return_distances=False,return_indices=True)
    iy,ix=nearest_owner[:,isolated]
    skin[isolated]=skin[iy,ix]
    side[isolated]=side[iy,ix]
    fringe[isolated]=fringe[iy,ix]
face_bridge=polygon([(844,650),(885,597),(929,583),(975,597),(1011,638),(1025,689),
                     (1038,749),(1017,857),(1014,929),(1003,947),(956,951),
                     (900,926),(855,897),(832,846)])
''')
s=s.replace('    disallow=(owner<=i)','''
    disallow=(owner<=i)
''')
s=s.replace('    if i==0:\n        alpha_halo[(owner==4)&(alpha>.98)]=1.','''
    if i==0:
        alpha_halo[(owner==4)&(alpha>.98)]=1.
        # Follow the nape/crown silhouette, limiting the front/back overlap.
        far_zone=polygon([(1160,115),(1518,112),(1518,1050),(931,1050),(925,960),
                          (964,743),(1086,540),(1140,336)])
        alpha_halo[far_zone&(owner!=4)]*=.45
    elif i==1:
        alpha_halo[face_bridge&(owner==3)&(alpha>.98)]=1.
''')
s=s.replace('    b=warp_artist(a)','''
    if i==4:
        safe=np.clip(.5+cv2.GaussianBlur(np.float32(bow),(0,0),1.35)*1.8-.9,0,1)
        a[...,3]*=safe
    b=warp_artist(a)''')
p.write_text(s,encoding="utf-8")
