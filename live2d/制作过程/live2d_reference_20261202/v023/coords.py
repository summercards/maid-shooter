from layers23 import *
idx=np.array([ri for ri in mesh["skirt_lace"]["triangles"]])
for k in ["skirt_lace","skirt_lace_back","pelvis","leg_left","leg_right"]:
    print(k)
    dat=mesh[k]
    for i,(x,y,z) in enumerate(dat["xy"]):
        if k.startswith("skirt") or (y<350. and ((k=="leg_right" and x<856) or (k=="leg_left" and x>724) or k=="pelvis")):
            print(i,round(x,1),round(y,1),[round(b,1) for b in dat["uv"][i]],max(dat["weights"][i].items(),key=lambda p:p[1])[0])
def inset(frame,name,a,b):
    x0,y0,x1,y1=a
    image=Image.open(out.parent/("v022/renders_v022/frame_%02d.png"%frame)).convert("RGB").crop(a).resize(((x1-x0)*4,(y1-y0)*4))
    image.save(out/(name+".png"))
inset(1,"first_gap",(660,225,728,292),None)
inset(5,"leg_join",(730,286,839,375),None)
inset(6,"peak_join",(714,275,827,369),None)

