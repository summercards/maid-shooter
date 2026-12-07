from pathlib import Path
p=Path(__file__).resolve().parent/"fit_attachment.py"
s=p.read_text("utf8")
marker='changes={}\nfor row in manifest["layers"]:'
new='''# Use the unobscured same-attachment upper thigh contours to repair the old
# skirt-shaped erasures in the leg mattes. Retain existing mesh triangles.
from PIL import ImageDraw
source_rgb=np.array(Image.open(cfg["source_file"]).convert("RGB"))
dH,dW=source_rgb.shape[:2]
skin_paths={
    "left":[(713,224),(715,237),(723,255),(734,269),(750,287),(765,303),
             (774,321),(780,330),(778,345),(774,361),(760,377),(689,373),
             (658,363),(661,340),(666,313),(673,286),(682,262),(696,243)],
    "right":[(784,301),(786,289),(795,274),(807,264),(823,254),(846,247),
              (869,245),(888,250),(904,258),(914,274),(918,288),(917,308),
              (924,327),(931,350),(937,369),(945,390),(943,404),(875,426),
              (844,417),(825,402),(813,380),(802,352),(794,330),(786,315)],
}
yy,xx=np.mgrid[:941,:1672]
masks={}
for key,poly in skin_paths.items():
    im=Image.new("L",(dW*2,dH*2))
    ImageDraw.Draw(im).polygon([(x*2,y*2) for x,y in poly],fill=255)
    native=np.asarray(im.resize((dW,dH),Image.Resampling.LANCZOS))
    mapped=cv2.warpAffine(native,m,(1672,941),flags=cv2.INTER_LINEAR)
    taper=np.clip((395.-yy)/40.,0,1)
    masks[key]=np.rint(mapped*taper).astype(np.uint8)
registered_source=cv2.warpAffine(source_rgb,m,(1672,941),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
geo=json.loads((root/"uv_carriers_at_rest.json").read_text("utf8"))
def projected(g):
    board=np.zeros(body_base,np.uint8)
    points=np.asarray(g["points"])
    for f in g["faces"]:
        cv2.fillConvexPoly(board,np.rint(points[f]*4).astype(np.int32),255,shift=2)
    return board
surface={k:projected(g) for k,g in geo.items()}
# Where the old thigh topology stops before the interior source skin contour,
# retain the matching pixels on the existing hip surface below the thighs.
for side in ("left","right"):
    skin=masks[side]
    foothold=ndimage.distance_transform_edt(surface["leg_"+side]>=128)
    edge_hold=np.clip((5.-foothold)/4.5,0,1)
    out_of_legs=(edge_hold*skin)[y0:y1,x0:x1]
    available=(surface["pelvis"][y0:y1,x0:x1]>0)
    put=(out_of_legs*(1-union.astype(float)/255.)*available)/255.
    bg=registered_source[y0:y1,x0:x1].astype(float)
    art=atlases[side]
    front=art[:,:,3].astype(float)/255
    bkg=put*(1-front)
    cover=front+bkg
    art[:,:,:3]=np.rint(np.divide(art[:,:,:3]*front[:,:,None]+bg*bkg[:,:,None],cover[:,:,None],
                    where=cover[:,:,None]>0,out=art[:,:,:3].astype(float).copy())).clip(0,255).astype(np.uint8)
    art[:,:,3]=np.rint(cover*255).astype(np.uint8)
changes={}
for row in manifest["layers"]:'''
assert marker in s
s=s.replace(marker,new)
before='''            nextimg=image.copy()
            nextimg[:,:,3]=np.rint(image[:,:,3]*(1-factor)).astype(np.uint8)
            assert np.array_equal(nextimg[:,:,:3],image[:,:,:3])
            assert np.array_equal(nextimg[max(408-ty,0):],image[max(408-ty,0):])'''
after='''            nextimg=image.copy()
            side=n.split("_")[1]
            donor=masks[side][ty:by,lx:rx].astype(float)/255
            update=donor*(1-factor)
            donorcolor=registered_source[ty:by,lx:rx]
            nextimg[:,:,:3]=np.rint(image[:,:,:3]*(1-update[:,:,None])+donorcolor*update[:,:,None]).astype(np.uint8)
            nextimg[:,:,3]=np.rint(np.maximum(image[:,:,3],255*donor)*(1-factor)).astype(np.uint8)
            assert np.array_equal(nextimg[max(408-ty,0):],image[max(408-ty,0):])'''
assert before in s
s=s.replace(before,after)
s=s.replace('"raster_only_thigh_join":changes','"source_jpeg_thigh_join":changes')
p.write_text(s,encoding="utf8")
