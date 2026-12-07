from pathlib import Path
p=Path(__file__).resolve().parent/"extract_attachment.py"
s=p.read_text("utf8")
base="unclean=(alpha>0)&(green>12)"
new='''y_mesh,x_mesh=np.mgrid[y0:y1,x0:x1]
edge_distance=ndi.distance_transform_edt(alpha>=115)
olive=(g>=r-10)&(g>b+15)
tip=((y_mesh>=323)&(x_mesh>=768)&(x_mesh<=804))
crest=(y_mesh<217)&(edge_distance<=2.6)
unclean=(alpha>0)&((green>12)|((tip|crest)&olive&(edge_distance<=3.2)))'''
assert base in s
s=s.replace(base,new)
s=s.replace('valid=(alpha>=140)&(green<=6)','valid=(alpha>=170)&(green<=6)&~unclean')
p.write_text(s,encoding="utf8")
