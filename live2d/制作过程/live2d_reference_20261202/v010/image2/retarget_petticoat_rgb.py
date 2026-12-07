"""Project new fabric colors into the existing petticoat UV envelope."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from hashlib import sha256
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np
from scipy import ndimage as ndi

def envelope(alpha,sigma):
    top=np.full(alpha.shape[1],float('nan'))
    bottom=top.copy()
    cols=np.indices(alpha.shape)[1]
    full=alpha>108
    for col in range(alpha.shape[1]):
        ys=np.flatnonzero(full[:,col])
        if len(ys)>3:
            top[col]=np.quantile(ys,.012)
            bottom[col]=np.quantile(ys,.987)
    active=np.isfinite(top)
    xi=np.arange(alpha.shape[1])
    if int(active.sum())<20:
        raise ValueError("Insufficient garment envelope.")
    top=np.interp(xi,xi[active],top[active])
    bottom=np.interp(xi,xi[active],bottom[active])
    return np.flatnonzero(active), ndi.gaussian_filter1d(top,sigma),ndi.gaussian_filter1d(bottom,sigma)

src=HERE.parents[1]/'v009'/'source'/'17_skirt_lace.png'
donor=HERE/'front_petticoat_rgba.png'
source=np.asarray(Image.open(src).convert('RGBA'))
source_alpha=source[:,:,3]
fresh=np.asarray(Image.open(donor).convert('RGBA'))
alpha_fresh=fresh[:,:,3]
oh,ow=source_alpha.shape
nh,nw=alpha_fresh.shape
oldx,oldt,oldb=envelope(source_alpha,1.05)
newx,newt,newb=envelope(alpha_fresh,max(1.5,(nw/ow)*1.05))
yy,xx=np.indices(source_alpha.shape,dtype=np.float32)
normalize_x=(xx-oldx.min())/float(oldx.max()-oldx.min())
x_new=newx.min()+np.clip(normalize_x,0,1)*(newx.max()-newx.min())
relative_hem=np.clip((yy-oldt[xx.astype(int)])/np.maximum(oldb[xx.astype(int)]-oldt[xx.astype(int)],3),0.,1.)
new_top=np.interp(x_new,np.arange(nw),newt)
new_bottom=np.interp(x_new,np.arange(nw),newb)
y_new=new_top+relative_hem*(new_bottom-new_top)

# Avoid ever sampling transparent/cyan staging RGB at the new hem.
safe=alpha_fresh>246
nearest=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
cloth=fresh[nearest[0],nearest[1],:3].astype(np.float32)
warp=np.stack([ndi.map_coordinates(cloth[:,:,c],[y_new,x_new],order=1,mode='nearest') for c in range(3)],axis=-1)
final=np.dstack((np.round(np.clip(warp,0,255)).astype(np.uint8),source_alpha))
final[source_alpha==0,:3]=0
name=HERE/'skirt_lace_image2_retarget.png'
Image.fromarray(final).save(name)
stored=np.asarray(Image.open(name).convert('RGBA'))
assert stored.shape==source.shape
assert np.array_equal(stored[:,:,3],source_alpha)
selected=source_alpha>=240
new_rgb=stored[selected,:3].astype(np.int16)
old_rgb=source[selected,:3].astype(np.int16)
caption=ImageFont.load_default(size=18)
proof=Image.new('RGB',(2*ow*2+32,oh*2+65),'#25303a')
draw=ImageDraw.Draw(proof)
for j,(label,pixels) in enumerate((('V009 - source geometry',source),('Image 2 - fabric in same geometry',stored))):
    x=8+j*(ow*2+16)
    layer=Image.fromarray(pixels).resize((ow*2,oh*2),Image.Resampling.LANCZOS)
    draw.text((x,14),label,fill='white',font=caption)
    proof.paste(layer,(x,51),layer)
proof.save(HERE/'skirt_lace_image2_retarget_proof.png')
red_count=int(np.sum((new_rgb[:,0]-new_rgb[:,1]>40)&(new_rgb[:,0]-new_rgb[:,2]>29)))
old_red=int(np.sum((old_rgb[:,0]-old_rgb[:,1]>40)&(old_rgb[:,0]-old_rgb[:,2]>29)))
rep={'output':name.name,'source':str(src),'donor':donor.name,
     'dimensions':[ow,oh],'alpha_byte_equal':True,'alpha_sha256':sha256(source_alpha.tobytes()).hexdigest(),
     'opaque_texture_pixels':int(selected.sum()),'opaque_rgb_changed_pixels':int(np.any(new_rgb!=old_rgb,axis=1).sum()),
     'red_contamination_threshold_count_old_new':[old_red,red_count],
     'opaque_median_rgb':[int(np.median(new_rgb[:,i])) for i in range(3)]}
(HERE/'skirt_lace_image2_retarget_report.json').write_text(json.dumps(rep,indent=2),encoding='utf8')
print(json.dumps(rep))
