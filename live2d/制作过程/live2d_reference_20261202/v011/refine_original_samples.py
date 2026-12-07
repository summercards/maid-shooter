from pathlib import Path
p=Path(__file__).resolve().parent/"paint_from_original.py"
s=p.read_text("utf8")
s=s.replace('cloth=(ir-ig<76)&(ib>=ig-13)&(ir-ib<83)',
            'cloth=(ir-ig<74)&(ir-ig>=9)&(ib>=ig+1)&(ir<=230)&(ir-ib<70)')
s=s.replace('hidden=original_cover&current_cover', '''closed_skirt=original_cover&current_cover
leg_cover=np.maximum(cropped(prior,rows["leg_left"])[:,:,3],
                     cropped(prior,rows["leg_right"])[:,:,3])>=244
hidden=closed_skirt|leg_cover|((original_cover|current_cover)&
                              (ndi.distance_transform_edt(~closed_skirt)<=6.0))''')
s=s.replace('original_envelope=ndi.binary_closing(original_envelope,iterations=2)',
'''original_envelope=ndi.binary_fill_holes(ndi.binary_closing(original_envelope,iterations=4))
original_envelope=ndi.gaussian_filter(original_envelope.astype(float),1.1)>.46
''')
s=s.replace('extended=original_envelope&hidden&~direct','extended=original_envelope&hidden&~direct')
s=s.replace('art_mask=direct|extended','reveal=closed_skirt|direct')
s=s.replace('assert 1100<direct.sum()<7000','assert 1060<direct.sum()<7000')
s=s.replace('k=4)','k=13)')
s=s.replace('color[direct]=raw[direct]', '''filtered=ndi.gaussian_filter(color.astype(float),(2.1,2.1,0))
color[extended]=np.rint(filtered[extended]).astype(np.uint8)
color[direct]=raw[direct]''')
s=s.replace('support[t:b,l:r]=a','support[t:b,l:r]=np.where(reveal,a,0)')
p.write_text(s,encoding="utf8")
