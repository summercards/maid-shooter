from project_layers import *
src=np.load(out/"evaluated_join.npz")
meta=json.loads((out/"seam_setup_v026.json").read_text())
chosen={int(k):v for k,v in meta["rear_profile"].items()}
key="skirt_lace_back"
marks=json.loads((out/"annotation_registered.json").read_text())["mark"]
xy_a=np.array(marks)
uf=np.rint(xy_a[:,0]+4-roi[0]).astype(int)
vf=np.rint(xy_a[:,1]-3-roi[1]).astype(int)
areas={(5):(693,229,707,244),(6):(693,227,707,243),(7):(703,220,718,239)}
variants={"v026":{},"m1":{0:.66,1:0,2:0,15:.37,16:0},
          "m2":{0:.63,1:0,2:0,15:.25,16:0},
          "m3":{0:.70,1:.08,2:0,15:.29,16:.03},
          "m4":{0:.63,1:0,2:0,15:.13,16:0},
          "m5":{0:.68,1:.04,2:0,15:.2,16:0}}
for tag,var in variants.items():
    blend=np.ones(len(src["old"][0]))
    for idx,v in var.items():
        blend[idx]=v/chosen[idx]
    estimate=src["old"]+(src["new"]-src["old"])*blend[:,None]
    def area(p):
        d=p[:,src["tris"],:2]
        a=d[:,:,1]-d[:,:,0]
        b=d[:,:,2]-d[:,:,0]
        return a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0]
    qa=np.min(area(estimate)/area(src["old"]))
    counts=[]
    for f,p in areas.items():
        x0,y0,x1,y1=p
        _,layers=compose(f,pos={key:estimate[4*(f-1),:,:2]})
        upper=np.maximum.reduce([layers[i][...,3] for i in ("skirt_lace","skirt_front","leg_left","pelvis","skirt_edge")])
        alpha=layers[key][...,3]
        bounds=np.s_[y0-roi[1]:y1-roi[1],x0-roi[0]:x1-roi[0]]
        counts.append(int(((alpha>.35)&(upper<.6))[bounds].sum()))
        if f==6:
            stroke=float((np.maximum.reduce([alpha,upper,layers["leg_right"][...,3]])[vf,uf]>.6).mean())
    print(tag,qa,counts,stroke)

