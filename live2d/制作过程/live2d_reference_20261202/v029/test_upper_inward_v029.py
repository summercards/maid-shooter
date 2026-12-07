from project_layers import *
d=out.parent/"v027"
fit=json.loads((out/"upper_stitch_v029.json").read_text("utf8"))
state=json.loads((out/"actual_pose_v029.json").read_text("utf8"))
plan=json.loads((d/"seam_positions_v027.json").read_text("utf8"))
topo=json.loads((d/"blend_projection_v027.json").read_text("utf8"))["tri"]
raw_uv=json.loads((out/"uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"][0]
uv={i:[1024*u,1024*(1-v)] for i,(u,v) in raw_uv}
mesh["join"]={"uv":[uv[i] for i in range(10)],"triangles":topo}
for value in (.0,.40,.60,.78,1.):
    worst=1.
    left_gain=0
    removed_old=0
    for f in (5,7,8):
        i=(f-1)*4
        old=np.array(state["old"][i])[:,:2]
        now=np.array(state["new"][i])[:,:2]
        now[0,0]+=value*fit["lift_px"][i];now[2,0]+=value*fit["lift_px"][i]/2
        _,z=compose(float(f))
        front=np.maximum.reduce([z[k][...,3] for k in ("skirt_lace","skirt_front","leg_left","pelvis","skirt_edge")])
        base=raster("join",old)[...,3]
        cur=raster("join",now)[...,3]
        holes=np.asarray(fit["test_holes"][str(float(f))],int)
        hit=cur[holes[:,1]-roi[1],holes[:,0]-roi[0]]
        worst=min(worst,float(hit.min()))
        left_after=(xy[...,0] < plan["tip"][i][0]+7)&(front<.52)
        left_gain+=int((left_after&(base<.35)&(cur>.55)).sum())
        removed_old+=int((left_after&(base>.55)&(cur<.35)).sum())
    print(value,"required opacity",worst,"new left pixels",left_gain,"removed baseline",removed_old)

