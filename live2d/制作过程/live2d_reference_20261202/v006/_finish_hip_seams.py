from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
spot='    amount=np.maximum(amount,filled*.94)'
s=s.replace(spot,spot+'''
    if part=="leg_right":
        # The old petticoat's baked coral/white scallops followed this much
        # wider trace than the original opacity mask. Draw the whole ribbon
        # as clean skin and taper into the intact leg shading below it.
        sunk=np.interp(np.arange(W),[788,810,829,846,866,882,900,918,934,950],
                        [318,289,295,296,312,318,332,345,366,387])[None,:]
        band=(X>=803)&(X<952)&(Y>273)&(Y<397)&(abs(Y-sunk)<31)
        fade=(1-smooth(abs(Y-sunk),15,31))*(1-smooth(X,947,952))
        local=(r-g>52)|(r-g<37)|(r-b<45)|(r<216)|(g-b>25)
        guide=band*clipped*fade*(.67+.33*local)
        # Preserve only the real outside highlight late in the silhouette,
        # not the detached, curved predecessor highlight inside the mesh.
        guide*=np.where((X>=947)&(Y>373)&shape_margin,.34,1.0)
        amount=np.maximum(amount,guide)
    else:
        strip=(X>=659)&(X<778)&(Y>=276)&(Y<330)&(distance<16)
        guide=(1-smooth(distance,5,16))*.93*strip*clipped
        amount=np.maximum(amount,guide)
''')
spot='    art[off]=0'
s=s.replace(spot,'''
    if part=="leg_left":
        # Retire the left cap which previously showed above the new waistband.
        upper=(Y<258)&(X<685)&(X>638)&~cap_hides
        tip=(Y<237)&(X<724)&(X>644)&~cap_hides
    else:
        # The bright pink wing at the wearer-right waist was former lace
        # artwork on the thigh. The bodice is independent above the join.
        upper=(Y<294)&(X>901)&(X<966)&~cap_hides
        tip=(Y<259)&(X>789)&(X<930)&~cap_hides
    off|=(upper|tip)&clipped
''' +spot)
s=s.replace('    if part in {"skirt_front","skirt_lace","skirt_edge","skirt_bow"}:',
            '    if part in {"skirt_front","skirt_lace","skirt_edge","skirt_bow","torso"}:')
p.write_text(s,encoding='utf-8')

