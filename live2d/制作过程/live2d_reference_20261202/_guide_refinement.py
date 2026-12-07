from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('opaque = ndi.binary_erosion(a > 251, iterations=1)', '''
guides={}
def load_guide(name):
    path=root/"image26"/name
    return np.asarray(Image.open(path).convert("RGB"),np.float32) if path.exists() else None
def guide_add(part,file,source_pins,guide_pins,guide_transform,guide_filter):
    image=load_guide(file)
    if image is None:
        return
    source_pins=np.column_stack((np.asarray(source_pins,dtype=float),np.ones(len(source_pins))))
    uv=np.linalg.lstsq(source_pins,np.asarray(guide_pins,dtype=float),rcond=None)[0]
    guides[part]=(image,uv,np.asarray(guide_transform),guide_filter)
guide_add("face","head_arm_legs_parts.png",
          [(1067,181),(1107,230),(1112,171),(1086,145)],
          [(1227,156),(1326,231),(1333,126),(1261,77)],
          [(1.0,1.0,1.0),(-1.5,3.0,3.0)], "skin")
guide_add("skirt_back","garment_parts.png",
          [(625,286),(766,185),(881,208),(949,399),(680,360)],
          [(802,328),(1074,58),(1362,122),(1477,387),(887,347)],
          [(0.54,0.47,0.50),(8.0,10.0,10.0)], "cloth")

def refine_hidden_with_guide(rgba, visible, hidden, index, offset):
    donor=guides.get(layers[index]["id"])
    if donor is None or not hidden.any():
        return 0
    picture,uv,transform,filter_kind=donor
    yy,xx=np.indices(visible.shape)
    sampled=np.stack((xx+offset[0],yy+offset[1],np.ones_like(xx)),axis=-1)@uv
    coords=sampled[...,::-1].transpose(2,0,1)
    recolor=np.stack([ndi.map_coordinates(picture[...,i], coords, order=1, mode="constant", cval=244)
                      for i in range(3)],axis=-1)
    rr,gg,bb=recolor.transpose(2,0,1)
    if filter_kind == "skin":
        legal=(rr>190)&(rr-gg>17)&(rr-bb>14)&(gg>130)&(sampled[...,0]>1165)
    else:
        legal=(rr-gg>29)&(rr-bb>22)&(rr<219)&(sampled[...,0]>795)&(sampled[...,1]<452)
    if not (hidden & legal).any():
        return 0
    buffered=ndi.gaussian_filter(legal.astype(np.float32),2.7)
    boundary=ndi.distance_transform_edt(~visible)
    blend=np.clip((boundary-3.5)/15.0,0,.66)*buffered*legal
    blend*=hidden
    image=rgba[...,:3].astype(np.float32)
    output=image*(1-blend[...,None])+(recolor*transform[0]+transform[1])*blend[...,None]
    mask=blend>.02
    rgba[mask,:3]=np.clip(np.round(output[mask]),0,255).astype(np.uint8)
    return int(mask.sum())

draw_order=list(range(len(layers)))
lace=next(i for i,item in enumerate(layers) if item["id"]=="skirt_lace")
front=next(i for i,item in enumerate(layers) if item["id"]=="skirt_front")
draw_order[lace],draw_order[front]=draw_order[front],draw_order[lace]
depth=np.array([draw_order.index(i) for i in range(len(layers))])
owner_depth=np.where(owner<0,-1,depth[np.maximum(owner,0)])
opaque = ndi.binary_erosion(a > 251, iterations=1)''')
s=s.replace('for i,item in enumerate(layers):\n    feature=item["feature"]','for rank,i in enumerate(draw_order):\n    item=layers[i]\n    feature=item["feature"]')
s=s.replace('protected=(owner > i) & opaque','protected=(owner_depth > rank) & opaque')
s=s.replace('    if i == face_idx:\n        # Restore','    guide_hidden_px=refine_hidden_with_guide(rgba,vv,hh,i,(x0,y0))\n    if i == face_idx:\n        # Restore')
s=s.replace('"file":filename,"bbox":box,"order":i,"hidden_fill_px":int(hh.sum()),','"file":filename,"bbox":box,"order":rank,"hidden_fill_px":int(hh.sum()),\n        "guide_hidden_px":guide_hidden_px,')
s=s.replace('"hidden",int(hh.sum()))','"hidden",int(hh.sum()),"image guide",guide_hidden_px)')
p.write_text(s,encoding="utf-8")

