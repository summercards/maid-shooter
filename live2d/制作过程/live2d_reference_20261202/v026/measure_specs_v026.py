from preview_join import *
src=np.load(out/"seam_bone_basis.npz")
f_ix=int(np.argmin(abs(src["frames"]-6)))
xys=src["poses"][f_ix]
tri=np.array(mesh[key]["triangles"])
y=np.arange(roi[1],roi[3])
dye=np.unique(np.rint(targets[:,1]).astype(int))
med=np.array([np.median(targets[np.rint(targets[:,1]).astype(int)==j,0]) for j in dye])
xguide=np.interp(y,dye,med,left=med[0],right=med[-1])
xx=np.arange(roi[0],roi[2])[None,:]
yy=y[:,None]
region=(yy>=267)&(yy<=321)&(xx<675)
def stats(spec):
    _,lay=try_fit(6,spec)
    cover=np.maximum.reduce([lay[k][...,3] for k in ("skirt_lace","skirt_front","leg_left","pelvis","skirt_edge")])
    opened=(lay[key][...,3]>.6)&(cover<.5)&region
    outside=opened&( (xx<xguide[:,None]-4)&(yy>=271) | (yy>300) )
    needed=(yy>=274)&(yy<=295)&(xx>=xguide[:,None]+3)&(xx<=xguide[:,None]+8)&(lay["leg_left"][...,3]<.5)&(lay["skirt_front"][...,3]<.5)
    covered=needed&((lay[key][...,3]>.65)|(lay["skirt_lace"][...,3]>.65))
    def det(arr):
        t=arr[tri]
        a=t[:,1]-t[:,0]
        b=t[:,2]-t[:,0]
        return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    fac=np.zeros(len(group_array))
    for i,v in chosen.items():fac[i]=v
    for i in (26,27,28,29):fac[i]*=spec[-1]
    yset=xys+(fac*group_array)[:,None]*np.array(spec[:2])
    min_area=np.min(det(yset)/det(xys))
    return int(covered.sum()),int(needed.sum()),int(outside.sum()),int(opened.sum()),float(min_area)
for a in [(-63,-13,1,.40),(-65,-12,1,.25),(-70,-17,1,.25),(-67,-16,1.,1.),(-71,-23,1,.35),(-70,-20,1,.1),(-77,-24,1,.25),(-68,-20,1,.50),(-72,-15,1,.35)]:
    print(a,stats(a))

