from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('soil=(R>=157)&(R-G>=41)&(R-B>=34)',
    'soil=(R>=190)&(R-G>=58)&(R-B>=49)&(B-G<12)')
s=s.replace('orig_cap=(original[...,0]>=157)&(original[...,0].astype(np.int16)-original[...,1]>=41)&(\n      original[...,0].astype(np.int16)-original[...,2]>=34)&changed',
'''orig_cap=(original[...,0]>=190)&(original[...,0].astype(np.int16)-original[...,1]>=58)&(
      original[...,0].astype(np.int16)-original[...,2]>=49)&(
      original[...,2].astype(np.int16)-original[...,1]<12)&changed
sealed_underlay=ndi.binary_fill_holes(original[...,3]>135)
isolated_false_slots=sealed_underlay&(original[...,3]<110)&(retouch[...,3]<95)&(Y<296)''')
s=s.replace('need=(lost>24)&receiver&(keep<210)&mesh_safe\n    fill=np.minimum(255., (lost+keep.astype(float)*.2))',
'''need=((lost>24)|isolated_false_slots)&receiver&(keep<210)&mesh_safe
    fill=np.minimum(255.,(lost+keep.astype(float)*.2))
    fill[isolated_false_slots]=255.''')
s=s.replace('receiver&(original[...,3]>0))]=0',
    'receiver&((original[...,3]>0)|isolated_false_slots))]=0')
s=s.replace('"pink_hidden_underdraw_pixels_removed":int(orig_cap.sum()),',
    '"pink_hidden_underdraw_pixels_removed":int(orig_cap.sum()),\n       "old_internal_matte_slots_recovered_space_px":int(isolated_false_slots.sum()),')
p.write_text(s,encoding="utf-8")

