from project_layers import *
key="skirt_lace_back"
diag=json.loads((out/"annotation_registered.json").read_text())
targets=np.array(diag["mark"])
chosen={0:.70,1:.17,2:.015,13:1.,14:.92,15:.50,16:.16,26:.28,27:.30,28:.14,29:.03}
group_array=np.array([sum(w for n,w in pairs.items() if n in ("pelvis","cloth_lace_far_01_fold")) for pairs in mesh[key]["weights"]])
def try_fit(f,spec):
    if spec is None:
        return compose(f)
    dx,dy,factor,cover=spec
    fac=np.zeros(len(group_array))
    for i,v in chosen.items():
        fac[i]=v
    for i in (26,27,28,29):
        fac[i]*=cover
    p=np.asarray(raw["motion"][f"{f:.2f}"][key],float)
    p=p+np.column_stack([fac*group_array*dx*factor,fac*group_array*dy*factor])
    return compose(f,pos={key:p})

catalog={"v025":None,"A":(-67,-16,1.,1.),"B":(-75,-11,1.,1.),"C":(-68,-29,1.,.70),
         "D":(-77,-23,1.,.85),"E":(-74,-9,1.,1.7)}
crop=(612,230,735,322)
cx,cy,cw,ch=crop[0]-roi[0],crop[1]-roi[1],crop[2]-roi[0],crop[3]-roi[1]
output=Image.new("RGB",((cw-cx)*3*3,((ch-cy)*3+22)*2),(55,58,62))
for i,(name,spec) in enumerate(catalog.items()):
    f=6
    a,layers=try_fit(f,spec)
    image=a.crop((cx,cy,cw,ch)).resize(((cw-cx)*3,(ch-cy)*3))
    x=(i%3)*image.width
    y=(i//3)*(image.height+22)
    output.paste(image,(x,y))
    dr=ImageDraw.Draw(output)
    dr.text((x+6,y+image.height+3),name,fill="#eee")
    # Count planned underlap and reveal on a band about two pixels inside the hand drawn line.
    u=np.rint(targets[:,0]+3.5-roi[0]).astype(int)
    v=np.rint(targets[:,1]-2.8-roi[1]).astype(int)
    rear=layers[key][v,u,3]
    front=layers["skirt_lace"][v,u,3]
    leg=layers["leg_left"][v,u,3]
    acceptable=np.maximum.reduce([rear,front,leg])
    print(name,"combined",np.mean(acceptable>.5),"rear",np.mean(rear>.5))
output.save(out/"join_candidates.jpg",quality=95)

