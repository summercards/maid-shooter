from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text("utf8")
i=s.index("far_y=(")
j=s.index("# Dilate RGB",i)
r='''# Pull the hidden fan from a deep, continuous lower strip. A soft blend is
# made on the already-visible side so the foreground seam never reappears
# painted inside the reconstructed far-side panel.
far_y=(780+100*np.clip((yy-120)/900,0,1)+36*(u-.5)**2).astype(np.float32)
far_iy=np.clip(np.rint(far_y).astype(np.int32),0,h-1)
far_x=(left[far_iy] + (right[far_iy]-left[far_iy])*(.14+.69*u)).astype(np.float32)
shadow_source=rear_visible&(safe_dt>=8)&(yy>=680)&(yy<=980)
nearest=ndi.distance_transform_edt(~shadow_source,return_distances=False,return_indices=True)
safe_raw=stable[nearest[0],nearest[1]]
mapped=cv2.remap(safe_raw,far_x,far_y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
edge_dist=ndi.distance_transform_edt(rear_visible).astype(np.float32)
blend=np.clip((edge_dist-5)/64.,0,1)[:,:,None]
blend=blend*blend*(3-2*blend)
graded=np.clip((530-yy)/550.,0,1)[:,:,None]
mapped*=1.-.17*graded
hidden=stable.astype(np.float32)*blend+mapped*(1.-blend)
replace=(shape & (edge_dist<69.)) | (outer>0)&(front_split>=.2)
back_rgb=stable.copy()
back_rgb[replace]=np.rint(np.clip(hidden[replace],0,255)).astype(np.uint8)
'''
p.write_text(s[:i]+r+s[j:],encoding="utf8")

