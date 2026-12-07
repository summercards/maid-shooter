from pathlib import Path
p=Path(__file__).resolve().parent/"paint_from_original.py"
s=p.read_text("utf8")
s=s.replace('reveal=closed_skirt|direct','reveal=direct')
s=s.replace('groups,n=ndi.label(a>=100)', '''# Retain the working V001 coverage underneath its original center seam.
# This keeps the narrow thigh contacts from exposing the dark back skirt.
known_base=cropped(prior,hip)
seam_support=(yy>=242)&(xx>=710)&(xx<=828)
a=np.maximum(a,known_base[:,:,3]*seam_support)
hidden|=(known_base[:,:,3]>0)&seam_support
groups,n=ndi.label(a>=100)''')
s=s.replace('color[extended]=np.rint(filtered[extended]).astype(np.uint8)',
'''fill_area=(a>0)&~direct
color[fill_area]=np.rint(filtered[fill_area]).astype(np.uint8)
# Use the exact attached pixel in the original visible part of the V001
# center as well, when it is a genuine cloth-colored source pixel.
fixed=(known_base[:,:,3]>210)&(semantic>130)&cloth&(owners==old["pelvis"]["order"])
color[fixed]=raw[fixed]''')
p.write_text(s,encoding="utf8")
