from plan_projection_v024 import np, out
from try_tuck_v024 import build_offsets
from scipy.optimize import minimize
import json
basis=np.load(out/"cloth_deform_inputs.npz")
goal=build_offsets(70.,47.,-8.)
output={}
for key,desired in goal.items():
    rest=basis[key+"_rest"]
    original=basis[key+"_p"]
    M=basis[key+"_A"]
    tri_all=basis[key+"_tri"]
    region=np.linalg.norm(desired,axis=1)>1.e-5
    if key=="skirt_lace":
        region|=(rest[:,0]<744)&(rest[:,1]>270)
    if key=="skirt_lace_back":
        region|=(rest[:,0]<805)&(rest[:,1]>230)
    vars=np.flatnonzero(region)
    tri=tri_all[region[tri_all].any(axis=1)]
    influence=np.zeros((len(rest),len(vars)),float)
    influence[vars,np.arange(len(vars))]=1
    reference=original[:,tri,:]
    ac=reference[:,:,1]-reference[:,:,0]
    bc=reference[:,:,2]-reference[:,:,0]
    area_ref=ac[...,0]*bc[...,1]-ac[...,1]*bc[...,0]
    ref_joints=M[:,tri]
    lookup=influence[tri]
    def areas(z,jac=False):
        deltas=influence@z.reshape(-1,2)
        live=original+np.einsum("fvij,vj->fvi",M,deltas)
        c=live[:,tri,:]
        a=c[:,:,1]-c[:,:,0]
        b=c[:,:,2]-c[:,:,0]
        area=a[...,0]*b[...,1]-a[...,1]*b[...,0]
        if not jac:
            return (area/area_ref).ravel()
        right=np.stack([b[...,1],-b[...,0]],axis=-1)
        left=np.stack([-a[...,1],a[...,0]],axis=-1)
        g=np.stack([-right-left,right,left],axis=2)
        local=np.einsum("ftci,ftcij->ftcj",g,ref_joints)/area_ref[:,:,None,None]
        dense=np.einsum("ftcj,tcn->ftnj",local,lookup)
        return dense.reshape(-1,len(z))
    init=desired[vars]
    weight=np.where(np.linalg.norm(init,axis=1)>1.,1.0,2.5)[:,None]
    preferred=.5
    big=2.5
    obj=lambda z: float(np.sum(weight*(z.reshape(-1,2)-init)**2))
    obj_der=lambda z: (2*weight*(z.reshape(-1,2)-init)).ravel()
    parts=(dict(type="ineq",fun=lambda z:areas(z)-preferred,jac=lambda z:areas(z,True)),
           dict(type="ineq",fun=lambda z:big-areas(z),jac=lambda z:-areas(z,True)))
    pred=areas(init.ravel())
    result=minimize(obj,np.zeros(init.size),jac=obj_der,constraints=parts,method="SLSQP",
                    options={"maxiter":150,"ftol":1.e-7})
    fitted=influence@result.x.reshape(-1,2)
    after=areas(result.x)
    assert after.min()>.49 and after.max()<2.51,(key,result.message,after.min(),after.max())
    print(key,"result",result.message,"before",pred.min(),pred.max(),"after",after.min(),after.max(),
          "largest_rest_offset",float(np.max(np.linalg.norm(fitted,axis=1))),"max_correction",float(np.max(np.abs(fitted-desired))),flush=True)
    output[key]=fitted.tolist()
(out/"fitted_cloth_offsets.json").write_text(json.dumps(output),"utf8")

