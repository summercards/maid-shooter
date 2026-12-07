from project_layers import *
key="skirt_lace"
for f in (1,3,4,5,6,7,8,9,10):
    t=raw["motion"][f"{f:.2f}"]
    frag=raster(key,t[key],want_map=True)
    _,lay=compose(f)
    mask=(lay[key][...,3]>.6)&(frag[...,0]<40)&(frag[...,1]>930)
    vv,uu=np.where(mask)
    print(f,"region",[(int(uu.min()+roi[0]),int(uu.max()+roi[0])),(int(vv.min()+roi[1]),int(vv.max()+roi[1]))],
          "distal row",[(int(u+roi[0]),[round(q,1) for q in frag[vv.max(),u]]) for u in uu[vv==vv.max()][::2]])
    for x,y in [(637,295),(644,296),(647,301),(640,307),(649,307),(650,320),(656,319)]:
        if f==5:print(x,y,frag[y-roi[1],x-roi[0]].tolist(),float(lay[key][y-roi[1],x-roi[0],3]))

