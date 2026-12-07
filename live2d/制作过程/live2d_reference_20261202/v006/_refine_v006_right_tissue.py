from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding='utf-8-sig')
tag='# A closed, quiet gray-violet waistcloth supports the upper seam from behind.'
s=s.replace(tag,'''
# In the east half, the fake fringe was baked into the original skin layer.
# Follow the source scallops as a color-repair mask but draw a continuous
# thigh now. Preserve the natural rim light along the real outside outline.
right=plate["leg_right"]
r,g,b=channels(right)
center_y=np.interp(np.arange(W),
    [780,792,807,819,832,846,860,872,884,897,910,922,934,946,955],
    [331,304,283,272,286,280,298,310,303,316,329,339,353,373,386])[None,:]
lane=(X>790)&(X<952)&(abs(Y-center_y)<20)&(Y<381)
skin_op=right[...,3]>0
rim=(ndi.distance_transform_edt(right[...,3]>115)<3)&(X>932)&(Y>359)
wrong=lane&skin_op&~rim&(((r-g)<38)&((r-b)<45)&(g>122) | (r<163) |
                        ((r-g)>65)&(g<142)&(r<225) | ((g-b)>30)&(r<238))
wrong|=ndi.binary_dilation(wrong,iterations=1)&lane&skin_op&~rim&((r-b)<52)
original=base["leg_right"]
a,gg,bb=channels(original)
seed=(original[...,3]>238)&(a>191)&(a-gg>20)&(a-bb>22)&(gg-bb<24)&(Y>=300)&(Y<431)
seed&=(abs(Y-center_y)>18)&(Y>=center_y+12)&(X>788)&(X<972)
fill=sample_fill(original,wrong,seed,3.7)
color=np.exp(-((X-828)/65)**2-((Y-309)/82)**2)
skin=np.dstack((223+17*color,145+30*color,139+27*color))
fill=.70*fill+.30*skin
soft=np.maximum(wrong*.985,ndi.gaussian_filter(wrong.astype(float),1.4)*.94)*lane
report["leg_right"]["remaining_baked_white_or_wine_px"]=use_paint(right,fill,soft)
''' +tag)
p.write_text(s,encoding='utf-8')

