from pathlib import Path
p=Path(__file__).resolve().parent/"paint_from_original.py"
s=p.read_text("utf8")
old='extended=original_envelope&hidden&~direct\nreveal=closed_skirt|direct'
new='''# Close only short interruptions between held-over cloth and the raw
# visible patch. In these interruptions the thigh still stays in front.
connected=ndi.binary_fill_holes(ndi.binary_closing((original_envelope&hidden)|direct,iterations=3))
near_backing=(ndi.distance_transform_edt(~hidden)<=4.0)
hidden|=connected&original_envelope&near_backing
extended=original_envelope&hidden&~direct
reveal=closed_skirt|direct'''
assert old in s
s=s.replace(old,new)
s=s.replace('assert np.count_nonzero((a>0)&~hidden&~direct)==0',
'''groups,n=ndi.label(a>=100)
counts=np.bincount(groups.ravel())
counts[0]=0
minor=(groups>0)&(groups!=np.argmax(counts))
a[minor&~direct]=0
assert np.count_nonzero((a>0)&~hidden&~direct)==0''')
p.write_text(s,encoding="utf8")
