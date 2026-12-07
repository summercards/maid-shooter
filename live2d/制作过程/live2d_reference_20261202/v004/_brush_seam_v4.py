from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
first='lace_shape=keep_one(ndi.binary_opening(lace_shape,circle(1)))'
s=s.replace(first,first+'''
# Reconstruct the full turn over the last scallops. The old seam ended in
# thin zigzags inside a thick strip, which looked like torn cloth in motion.
heeled_lace=shape([(845,252),(857,241),(886,239),(911,254),(932,281),(949,322),
    (953,350),(950,368),(947,382),(942,377),(939,366),(938,359),(931,350),
    (923,343),(917,334),(908,329),(902,331),(897,325),(895,313),(889,307),
    (881,306),(875,311),(866,308),(856,302),(852,292),(847,288)])
section=(X>=852)&(Y>=283)
lace_shape=(lace_shape&~section) | (lace_shape&section&heeled_lace) | (
    heeled_lace&section&(alpha>194)&(ndi.distance_transform_edt(~lace_shape)<9.7))
lace_shape=keep_one(ndi.binary_fill_holes(ndi.binary_closing(lace_shape,circle(3))))
''')
point='    paint=paint*(1-weight[...,None])+donor*weight[...,None]'
s=s.replace(point,point+'''
    # Keep source folds on the broad surfaces. Restore the two deeper edge
    # seams as physically continuous dyed fabric before the color is feathered.
    if part=="skirt_front":
        contour=rightx[sy,0]
        seam=np.clip((sx-contour+28)/10,0,1)*np.clip((sy-220)/23,0,1)
        seam*=1-np.clip((sy-411)/10,0,1)*.10
        q=(sx-contour+16)/12
        glint=np.exp(-q*q)
        folds=np.cos((sx-contour)*.24+.08*(sy-221))
        c1=np.dstack((52+79*glint+6*folds,19+39*glint+4*folds,27+45*glint+5*folds))
        stitch=(np.exp(-((sx-contour+5.2)/1.35)**2)*11)[...,None]
        c1+=stitch*np.array([1.,.50,.57])
        d=np.clip((donors_safe*.38)[...,None],0,.38)
        c1=c1*(1-d)+donor*d
        amount=(.96*seam)[...,None]
        paint=paint*(1-amount)+c1*amount
    elif part=="skirt_back":
        seam=np.clip((681-sx)/27,0,1)*np.clip((sy-257)/18,0,1)
        roll=.5+.5*np.cos((sx-642)*.115+(sy-284)*.031)
        c1=np.dstack((36+24*roll,14+14*roll,24+14*roll))
        d=np.clip((donors_safe*.32)[...,None],0,.32)
        c1=c1*(1-d)+donor*d
        amount=(.93*seam)[...,None]
        paint=paint*(1-amount)+c1*amount
    elif part=="skirt_lace":
        right_join=np.clip((sx-861)/18,0,1)*np.clip((sy-302)/17,0,1)
        body=(old[part][sl][...,3]>=222) & ~bad & actual
        # The existing cream crest and highlights stay in place. Color the
        # missing stitches along the lower fold as a single continuous seam.
        blend=(right_join*(~body)*.61)[...,None]
        q=(.53*blur+.27*grad+.20*soft)
        a=donors_safe[...,None]*.46
        q=q*(1-a)+donor*a
        paint=paint*(1-blend)+q*blend
    elif part=="skirt_edge":
        top=np.clip((231-sy)/17,0,1)
        limit=top*(.46+.24*donors_safe)
        margin=np.stack((181+20*fan,121+17*fan,133+18*fan),axis=-1)
        a=donors_safe[...,None]*.40
        margin=margin*(1-a)+donor*a
        paint=paint*(1-limit[...,None])+margin*limit[...,None]
''')
s=s.replace('petticoat_support_target_px=22)',
'''petticoat_support_target_px=22)
lace=replacements["skirt_lace"][...,3]>=128
outer=replacements["skirt_front"][...,3]>=128
lace_exposed=lace&~outer
overlap=lace&outer
passages=ndi.distance_transform_edt(~lace_exposed)
stats["petticoat_overlap_area_px"]=int(overlap.sum())
stats["petticoat_overlap_pixels_at_least_18_px_from_exposed_hem"]=int((overlap&(passages>=18)).sum())
stats["petticoat_overlap_pixels_at_least_22_px_from_exposed_hem"]=int((overlap&(passages>=22)).sum())''')
p.write_text(s,encoding="utf-8")

