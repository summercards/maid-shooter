from pathlib import Path
r=Path(__file__).resolve().parent
p=r/"paint_bilateral.py"
s=p.read_text("utf8")
marker="assert support.sum()>80000,(raw_path,support.sum())"
new='''# The generated openings include a visible far-side return. The costume
# faces on this puppet use the same light as the legs, so transfer only the
# external cloth face when mapping each panel into the UV envelope.
if new_model_input:
    front_outline=np.array([
        (142,409),(164,403),(193,407),(228,425),(267,452),(304,495),
        (343,548),(390,596),(433,636),(477,679),(516,724),(535,743),
        (551,709),(575,675),(616,636),(659,609),(707,582),(756,563),
        (801,556),(845,555),(882,562),(913,577),
    ],dtype=float)
    raw_limit=np.interp(np.arange(art.shape[1]),front_outline[:,0],front_outline[:,1])
    support &= np.arange(art.shape[0])[:,None] <= raw_limit[None,:]
'''
assert marker in s
s=s.replace(marker,new+marker)
s=s.replace('color=np.rint(np.clip(color,0,255)).astype(np.uint8)',
'''left_volume=4.5*np.exp(-((xx-722)/39)**2-((yy-240)/30)**2)
right_volume=5.0*np.exp(-((xx-840)/51)**2-((yy-253)/40)**2)
color+=(left_volume+right_volume)[:,:,None]
color=np.rint(np.clip(color,0,255)).astype(np.uint8)''')
p.write_text(s,encoding="utf8")
p=r/"build_v011.py"
s=p.read_text("utf8").replace('scene["胯部图层数"]=2','scene["胯部图层数"]=2\nscene["内搭说明"]="左右两张固定独立贴图，共用原有骨盆蒙皮面片和深度。"')
p.write_text(s,encoding="utf8")
