from pathlib import Path
p=Path(__file__).resolve().parent/"fit_attachment.py"
s=p.read_text("utf-8-sig")
s=s.replace('dH,dW=source_rgb.shape[:2]', '''dH,dW=source_rgb.shape[:2]
R,G,B=source_rgb.astype(np.int16).transpose(2,0,1)
green=G-np.maximum(R,B)
foreground_gate=np.clip((11.-green)/20.,0,1)
# Use the adjacent colors on the supplied thigh when the JPEG's edge is
# mixed with the green screen. Whole skin colors away from the matte stay.
spill=(green>-8)&(R<245)
valid_skin=(R>G+18)&(G>67)&(B>65)
indices=ndi.distance_transform_edt(~valid_skin,return_indices=True,return_distances=False)
skin_rgb=source_rgb.copy()
skin_rgb[spill]=source_rgb[indices[0][spill],indices[1][spill]]''')
s=s.replace('native=np.asarray(im.resize((dW,dH),Image.Resampling.LANCZOS))',
'''native=np.asarray(im.resize((dW,dH),Image.Resampling.LANCZOS))
    native=np.rint(native*foreground_gate).astype(np.uint8)''')
s=s.replace('registered_source=cv2.warpAffine(source_rgb','registered_source=cv2.warpAffine(skin_rgb')
p.write_text(s,encoding="utf8")
p=p.with_name("present_v012.py")
s=p.read_text("utf-8-sig").replace('xx.min()>645','xx.min()>622').replace('yy.max()<410','yy.max()<421')
s=s.replace('changed_silhouette=[]','changed_silhouette=[]\nnew_green=[]')
s=s.replace('    changed_extents.append', '''    def green_spill(im):
        red,gre,blu,opacity=im[215:422,625:974].astype(np.int16).transpose(2,0,1)
        return (opacity>=135)&(gre-np.maximum(red,blu)>=19)
    new_green.append(int(np.count_nonzero(green_spill(current)&~green_spill(baseline))))
    changed_extents.append''')
s=s.replace('L=arr(r/"left_only.png")', 'assert sum(new_green)==0,new_green\nL=arr(r/"left_only.png")')
s=s.replace('"single_rendered_garment":True','"single_rendered_garment":True,"new_visible_green_spill_pixels":new_green')
p.write_text(s,encoding="utf8")
