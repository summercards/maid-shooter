from pathlib import Path
p=Path(__file__).resolve().parent/'rebuild_fabric_edges.py'
s=p.read_text("utf8")
lower=s.index("def clean_root(")
higher=s.index("\nfor row in doc",lower)
s=s[:lower]+'''registration=json.loads((root.parent/"v012/registration.json").read_text("utf8"))
registered_source=cv2.warpAffine(
    np.array(Image.open(registration["source_file"]).convert("RGB")),
    np.array(registration["matrix"]),(1672,941),flags=cv2.INTER_LINEAR,
    borderMode=cv2.BORDER_REPLICATE)
def clean_root(pixels):
    y,x=grid("leg_right")
    # The cut follows the unobstructed source limb and sits inside the
    # underwear seam. Outside the repaired root, color and alpha stay exact.
    inner=smoothline([(239,833),(248,826),(258,808),(273,794),(287,786),
                      (302,787),(311,790),(320,796),(330,801),(345,807),
                      (360,811),(376,819),(392,827),(405,836),(422,848)],y)
    outer=smoothline([(229,898),(245,906),(259,905),(274,911),(290,916),
                      (307,916),(319,920),(333,925),(350,933),(369,939),
                      (390,947),(416,956),(427,962)],y)
    upper=smoothline([(785,300),(798,280),(813,268),(829,260),(849,254),
                      (868,253),(886,254),(902,260),(910,271),(917,288)],x)
    side_trim=(1-s(x,inner-.55,inner+.7))
    side_trim=np.maximum(side_trim,s(x,outer-.55,outer+.7))
    top_trim=(1-s(y,upper-.7,upper+.6))*(1-s(y,276,304))
    trim=np.maximum(side_trim,top_trim)
    strength=1-s(y,405,430)
    before=pixels.copy()
    confidence=s(y,287,302)*(1-s(y,331,355))
    # Recover the original skin in the narrow source gap next to old cloth.
    join=confidence*s(x,902,912)*(1-s(x,outer-1,outer+.3))
    alpha=np.maximum(before[:,:,3],255*join)
    pixels[:,:,3]=np.rint(alpha*(1-strength*trim)).astype(np.uint8)
    rim=np.maximum(s(x,outer-20,outer-5)*(1-s(y,343,378)),
                   (1-s(x,inner+2,inner+9))*s(y,317,336)*(1-s(y,391,427)))
    rim=np.maximum(rim,(1-s(y,upper+1,upper+8))*(1-s(y,275,302)))
    sample_x=np.minimum(np.maximum(x,inner+2.8),np.maximum(inner+2.8,outer-4.5))
    sample_y=np.maximum(y,upper+3)
    donor=np.stack([ndi.map_coordinates(registered_source[:,:,i],[sample_y,sample_x],
                    order=1,mode="nearest") for i in range(3)],axis=-1)
    amount=(np.maximum(rim,join)*(pixels[:,:,3]>0))[:,:,None]
    pixels[:,:,:3]=np.rint(before[:,:,:3]*(1-amount)+donor*amount).astype(np.uint8)
    solid=pixels[:,:,3]>=130
    core=keep_largest(solid)
    scraps=(y<425)&(pixels[:,:,3]>0)&(ndi.distance_transform_edt(~core)>2.3)
    pixels[scraps,3]=0
    assert np.array_equal(before[y>=430],pixels[y>=430])
    assert np.any(before[:,:,3]!=pixels[:,:,3])
    return {"removed_root_texels":int(np.count_nonzero(before[:,:,3]>pixels[:,:,3])),
            "restored_skin_texels":int(np.count_nonzero((before[:,:,:3]!=pixels[:,:,:3]).any(axis=2))),
            "detached_texels_removed":int(scraps.sum())}
'''+s[higher:]
s=s.replace('clean_root(row,before)','clean_root(before)')
p.write_text(s,encoding='utf8')

