from plan_projection_v024 import *
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def build_offsets(amount,front_amount,through):
    pa=np.array(mesh["skirt_lace_back"]["xy"])
    x,y=pa[:,0],pa[:,1]
    # Tuck the far panel along the left return, taper into the unchanged center pleats.
    off=amount*smooth((786-x)/133.)*(.65+.35*smooth((y-240)/69))
    rear=np.column_stack((off,off*0))
    pf=np.array(mesh["skirt_lace"]["xy"])
    x,y=pf[:,0],pf[:,1]
    cover=smooth((y-291)/45)*smooth((735-x)/64)
    fore=np.column_stack((front_amount*cover,through*cover))
    return {"skirt_lace_back":rear,"skirt_lace":fore}
def candidate(f,spec):
    if spec is None:
        return compose(f)
    offsets=build_offsets(*spec)
    pos={}
    for k,z in offsets.items():
        p=np.array(raw["motion"][str(f)][k])
        p[:,:2]+=z
        pos[k]=p
    return compose(f,pos=pos)
designs={"v023":None,"A":(58.,27.,5.),"B":(67.,33.,1.),"C":(64.,23.,-2.),"D":(78.,36.,5.)}
if __name__=="__main__":
    dx,dy=(roi[2]-roi[0],roi[3]-roi[1])
    panel=Image.new("RGB",(len(designs)*dx,3*(dy+18)),(60,61,65))
    for i,(name,spec) in enumerate(designs.items()):
        for j,f in enumerate((1,5,6)):
            pic,_=candidate(f,spec)
            x,y=i*dx,j*(dy+18)
            panel.paste(pic,(x,y))
            ImageDraw.Draw(panel).text((x+4,y+dy+2),f"{name}, frame {f}",fill="white")
    panel.save(out/"tuck_candidates.jpg",quality=95)

