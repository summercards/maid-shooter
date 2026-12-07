from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
s=s.replace('(923,210),(934,202),(951,196),(963,195),(985,196),(1007,190)', '(923,205),(934,199),(950,192),(961,192),(984,192),(1007,190)')
s=s.replace('(901,225),(936,199),(974,194),(1040,188),(1072,201)', '(901,225),(922,202),(939,188),(961,185),(987,187),(1013,192),(1040,193),(1072,201)')
s=s.replace('(1053,204),(1037,208),(1027,207),(1010,205),(992,202),(975,203),(947,198),(928,193)', '(1053,204),(1045,207),(1037,207),(1031,208),(1023,205),(1016,205),(1010,202),(1003,201),(996,200),(989,202),(983,198),(979,200),(973,195),(967,197),(961,194),(951,193),(942,192),(934,194),(928,193)')
s=s.replace('unassigned = (owner < 0) & subject', '''
# Reassign isolated pixels on the color-traced skirt and thigh boundaries to
# their surrounding patch. Independent motion otherwise pulls those pixels out.
ribbon_region=np.zeros(owner.shape,dtype=bool)
ribbon_region[205:430,616:974]=True
seam_ids={i for i,part in enumerate(layers) if part["group"] in {"裙摆","腿部","臀部"}}
votes=np.zeros(owner.shape,dtype=np.uint8)
voted=owner.copy()
for index in seam_ids:
    support=ndi.convolve((owner==index).astype(np.uint8),np.ones((3,3),dtype=np.uint8),mode="constant")
    choose=support>votes
    voted[choose]=index
    votes[choose]=support[choose]
owner[ribbon_region & (votes>=6) & np.isin(owner,list(seam_ids)) & (a>245)] = voted[ribbon_region & (votes>=6) & np.isin(owner,list(seam_ids)) & (a>245)]
unassigned = (owner < 0) & subject''')
s=s.replace('    if part.startswith("arm_") and np.count_nonzero(solid) < 125:', '''
    if part == "torso":
        Y,X=np.indices(visible.shape)
        nape=(Y+yo<210)&(X+xo>923)&(X+xo<1050)
        visible_skin=solid & (rgba[...,0]>212) & ((rgba[...,0].astype(int)-rgba[...,1])>22)
        if (nape&hidden).any() and visible_skin.any():
            skin_coords=ndi.distance_transform_edt(~visible_skin,return_distances=False,return_indices=True)
            skin=ndi.gaussian_filter(rgba[skin_coords[0],skin_coords[1],:3].astype(np.float32),(2.0,2.0,0))
            painted[nape]=.4*painted[nape]+.6*skin[nape]
    if part.startswith("arm_") and np.count_nonzero(solid) < 125:''')
s=s.replace('    box=bbox(visible|hidden,2)', '''
    if item["id"] == "thigh_left":
        yy,xx=np.ogrid[:h,:w]
        hidden &= xx >= (647+np.clip((yy-310)/8,0,8))
    box=bbox(visible|hidden,2)''')
s=s.replace('background.alpha_composite(imdebug.point(lambda v:v) if False else Image.blend(Image.new("RGBA",(w,h)),imdebug,.35))\nImageDraw.Draw(background)', 'background.alpha_composite(Image.blend(Image.new("RGBA",(w,h)),imdebug,.35))')
p.write_text(s,encoding="utf-8")

