"""Alternate thigh color while the skirt has lifted, leaving layer alpha identical."""
from pathlib import Path
import sys,hashlib,json
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import ndimage as ndi

source=root/"hip_refine_source_seam"/"layers"
out=root/"lift_rasters"
out.mkdir(exist_ok=True)
manifest=json.loads((source/"layers.json").read_text(encoding="utf-8"))
rows={row["id"]:row for row in manifest["layers"]}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ease(v,lo,hi):
    a=np.clip((v-lo)/(hi-lo),0.,1.)
    return a*a*(3-2*a)

spec={
 "leg_left":{
    "x":[655,671,685,700,713,725,736,750,766,777,795,809],
    "y":[328,307,280,266,257,262,270,276,283,293,315,333],
    "axle":[(225,725,52),(280,723,59),(325,715,60),(368,707,61),(398,695,61)],
    "poly": [(654,347),(659,299),(678,269),(691,250),(708,237),(734,231),(760,243),
             (777,258),(790,273),(801,295),(798,321),(767,332),(727,333),(693,331)],
    "bounds":(650,801,245,357),"sample_range":(300,368),"protect":370},
 "leg_right":{
    "x":[782,794,806,818,833,848,862,875,888,902,915,928,939,950,959],
    "y":[325,303,286,276,288,292,307,312,321,332,342,353,365,384,399],
    "axle":[(245,826,50),(286,846,57),(333,876,64),(380,900,65),(422,922,66)],
    "poly":[(779,322),(791,282),(811,256),(830,258),(855,263),(879,278),(905,298),
            (927,327),(944,356),(955,380),(949,396),(936,390),(905,373),(877,355),
            (845,342),(812,344)],
    "bounds":(780,954,262,404),"sample_range":(315,405),"protect":402},
}
review={}
def render_alternate(k,q):
    row=rows[k]
    l,t,r,b=row["bbox"]
    path=source/row["file"]
    ref=np.asarray(Image.open(path).convert("RGBA"))
    rgb=ref[...,:3].astype(np.float32)
    rr,gg,bb=rgb.transpose(2,0,1)
    Y,X=np.mgrid[t:b,l:r]
    seam=np.interp(X[0],q["x"],q["y"])[None,:]
    yy,ctr,wd=np.asarray(q["axle"],float).T
    center=np.interp(Y[:,0],yy,ctr)[:,None]
    width=np.interp(Y[:,0],yy,wd)[:,None]
    u=(X-center)/width
    v=(Y-341)/80
    angular=abs(u)
    d=Y-seam
    alpha=ref[...,3]
    xlo,xhi,ylo,yhi=q["bounds"]
    scope= (X>=xlo)&(X<=xhi)&(Y>=ylo)&(Y<=yhi)&(Y<408)&(alpha>4)
    shape=Image.new("L",(r-l,b-t),0)
    ImageDraw.Draw(shape).polygon([(x-l,y-t) for x,y in q["poly"]],fill=255)
    pattern=np.array(shape)>127
    # Use only the true clean skin below the removed cast edge as the
    # measured ink anchors. The old paper white/red/black fringe is excluded.
    ymin,ymax=q["sample_range"]
    sample=(alpha>246)&(d>23)&(Y>=ymin)&(Y<ymax)&(angular<.89)&(
        (rr>201)&(rr-gg>22)&(rr-gg<59)&(rr-bb>27)&(gg-bb<25))
    terms=np.stack((np.ones(Y.shape),u,v,u*u,u*v,v*v),-1)
    coefficients=np.linalg.lstsq(terms[sample],rgb[sample],rcond=None)[0]
    smooth_skin=terms @ coefficients
    smooth_skin=np.clip(smooth_skin,np.array([211,149,145]),np.array([255,225,221]))
    lit=np.exp(-((u+.17)/.83)**2-((Y-333)/107)**2)
    arc=np.exp(-((u-.39)/.74)**2-((Y-298)/83)**2)
    edge=ease(angular,.50,1.05)
    shaped=np.dstack((236+13*lit+2*arc-14*edge,
                     173+29*lit+4*arc-29*edge,
                     165+28*lit+4*arc-25*edge))
    sk=(.68*smooth_skin+.32*shaped).astype(np.float32)
    # Full strength around the old scallop, with longitudinal and radial
    # fades. Slightly blend back the real outer leg highlight near the edge.
    before=1-ease(-d,12,26)
    after=1-ease(d,12,25)
    hx=ease(X,xlo,xlo+8)*(1-ease(X,xhi-7,xhi))
    hy=ease(Y,ylo,ylo+7)*(1-ease(Y,yhi-9,yhi))
    full=before*after*hx*hy
    if k=="leg_right":
      # Upper-right fake paper slashes can remain inside the old texture
      # even outside the best-fitting approximate edge. Kill only their ink.
      old_pigment=(rr<163)|((rr-gg)>65)|((rr-bb)<40)|((gg-bb)>33)
    else:
      old_pigment=(rr<172)|((rr-gg)>60)|((rr-bb)<35)
    old_ink=pattern&old_pigment&scope&(abs(d)<29)
    strong=ndi.gaussian_filter(old_ink.astype(np.float32),1.35)
    weight=np.maximum(full,np.maximum(old_ink*.99,strong*.94))
    true_rim=(alpha>249)&(rr>244)&(gg>222)&(u>.76)&(Y>q["protect"]-11)
    weight=np.minimum(weight,np.where(true_rim,.27,1.))
    weight*=scope
    alt=ref.copy()
    mixed=rgb*(1-weight[...,None])+sk*weight[...,None]
    changed=weight>0.002
    alt[changed,:3]=np.rint(mixed[changed]).clip(0,255).astype(np.uint8)
    # Extend color into the already-transparent UV padding only if a
    # visible corrected pixel touches it. Alpha and dimensions never change.
    solid=alpha>0
    transparent_near=(alpha==0)&(ndi.distance_transform_edt(~solid)<2.5)&(Y<408)
    iv=ndi.distance_transform_edt(~solid,return_distances=False,return_indices=True)
    rim_near=transparent_near&changed[iv[0],iv[1]]
    alt[rim_near,:3]=alt[iv[0][rim_near],iv[1][rim_near],:3]
    dest=out/(k+"_lift.png")
    Image.fromarray(alt).save(dest)
    m=(alt!=ref).any(axis=2)
    review[k]=(ref,alt,row)
    return {"file":dest.name,"bbox":row["bbox"],"reference_sha256":sha(path),"lift_sha256":sha(dest),
        "alpha_byte_identical":bool(np.array_equal(alt[...,3],ref[...,3])),
        "y408_down_byte_identical":bool(np.array_equal(alt[max(0,408-t):],ref[max(0,408-t):])),
        "visible_rgb_changed_px":int((m&(alpha>0)).sum()),"strong_old_pigment_px":int(old_ink.sum()),
        "masked_skin_area_px":int(changed.sum()),
        "skin_color_reference_px":int(sample.sum())}
notes={"source":"hip_refine_source_seam","layers":{k:render_alternate(k,v) for k,v in spec.items()},
       "integration":"Blend RGB only when cloth is lifted. Use unaltered original alpha and original still texture at weight zero."}
(out/"lift_rasters.json").write_text(json.dumps(notes,indent=2,ensure_ascii=False),encoding="utf-8")
proof=Image.new("RGBA",(1080,420),(39,51,65,255))
draw=ImageDraw.Draw(proof)
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",17)
for j,k in enumerate(spec):
    a,b,r=review[k]
    l,t,x,y=r["bbox"]
    sb=(655,238,808,404) if k=="leg_left" else (783,254,955,409)
    for i,i2 in enumerate((a,b)):
        layer=Image.new("RGBA",manifest["canvas"])
        layer.alpha_composite(Image.fromarray(i2),(l,t))
        px=11+(j*2+i)*267
        draw.text((px,13),k+(" source" if i==0 else " lifted"),font=font,fill="white")
        part=layer.crop(sb)
        proof.alpha_composite(part.resize((round(part.width*1.49),round(part.height*1.49))),dest=(px,47))
proof.save(out/"lift_rasters_proof.png")
print(json.dumps(notes,ensure_ascii=False,indent=2))

