"""Register Nano Banana's lock silhouettes, restore the R04 ink edges and complete the underlaps."""
from pathlib import Path
import json
import cv2
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from locks import ART, OLD, NAMES, CANDIDATES, PATHS, box, save_json

def polygon(shape, points):
    out=np.zeros(shape,np.uint8)
    cv2.fillPoly(out,[np.int32(points)],1)
    return out.astype(bool)

def split(view, original, candidates):
    height,width=original.shape[:2]
    yy,xx=np.indices((height,width))
    owner=np.full(yy.shape,NAMES.index('Core'),np.int8)
    def assign(name,mask):
        owner[mask]=NAMES.index(name)
    def before(points):
        return yy < np.interp(xx,*np.transpose(points))
    def region(points):
        return polygon(yy.shape,points)
    def candidate(i):
        return candidates[i-1][:,:,3]>140
    if view=='L':
        assign('Air',before([(80,139),(111,120),(159,120),(178,125),(198,140),(227,121),
                              (253,111),(283,102),(315,92),(345,80),(374,73),(400,81)]))
        assign('Thread',region([(1,146),(81,137),(107,123),(88,150),(73,191),(58,209),(1,209)]))
        assign('Wave',region([(79,151),(83,138),(104,124),(129,120),(154,121),(176,126),
                               (185,135),(198,137),(206,116),(222,104),(240,98),(252,98),
                               (282,104),(313,96),(345,83),(376,72),(396,70),(391,112),
                               (324,147),(261,146),(217,177),(191,180),(163,162),(145,154),
                               (125,159),(111,177),(125,206),(78,209)]))
        assign('Spiral',region([(125,214),(143,201),(147,193),(159,185),(181,180),
                                 (197,175),(205,167),(218,160),(224,147),(234,139),
                                 (250,135),(275,135),(300,135),(320,128),(336,119),
                                 (349,117),(356,127),(350,142),(336,154),(314,158),
                                 (283,155),(262,159),(243,168),(230,185),(224,202),
                                 (218,215),(211,223),(193,210),(175,210),(169,226),(124,234)]))
        # Follow the true ink of the diagonal foreground ribbon and its hook.
        assign('Spiral',candidate(4)&(xx<330)&(yy>148)&(before([(130,231),(218,218),(288,169),(330,159)])))
        assign('Thread',(xx<76)&(yy>139))
        assign('Air',(yy<101)&(xx>310))
        assign('Core',(yy>166)&(xx>263))
        assign('Air',(xx>79)&(xx<202)&before([(86,134),(111,119),(134,118),(157,119),(178,124),(202,135)]))
        assign('Air',(xx>213)&before([(219,94),(248,96),(283,101),(317,91),(350,77),(381,76)]))
        assign('Wave',(xx>214)&(xx<345)&(yy>=96)&(yy<116)&(owner==2))
        assign('Wave',(xx<132)&(xx>82)&(yy<189)&(yy>140)&(owner==2))
        assign('Wave',(xx>126)&(xx<204)&(yy<149)&(owner==2))
        assign('Air',(xx>299)&(yy<104)&(owner==2))
        assign('Air',(xx>279)&(yy<98))
    elif view=='B':
        assign('Thread',before([(38,165),(78,166),(103,97),(128,89),(149,78),(182,96),(259,115)]))
        assign('Air',before([(80,91),(108,87),(122,92),(136,82),(148,76),(166,78),
                              (196,90),(222,91),(244,93),(281,109)]))
        assign('Wave',region([(52,168),(68,151),(72,127),(79,113),(91,103),(111,95),
                               (129,94),(158,99),(183,107),(174,121),(142,119),(120,121),
                               (116,139),(129,165),(127,190),(106,222),(52,223)]))
        assign('Thread',(xx<72)&(yy<161))
        assign('Spiral',region([(125,126),(136,111),(160,97),(179,93),(194,95),(214,108),
                                 (224,107),(238,102),(259,94),(273,103),(261,125),(241,129),
                                 (217,119),(203,128),(185,115),(168,115),(157,126),(157,138),
                                 (176,154),(166,182),(132,194),(128,156),(141,146)]))
        assign('Spiral',(xx>131)&(xx<172)&(yy>=153))
        assign('Wave',(yy>176)&(xx<132))
        assign('Air',(yy<89)&(xx<120))
        assign('Thread',(xx>122)&(xx<174)&(yy<84)&(yy>63)&(owner==0))
        assign('Thread',(xx>=120)&(xx<184)&(yy>73)&(yy<96)&(owner==2))
        assign('Core',(xx>161)&(yy>110)&(owner==3))
        assign('Wave',(xx<122)&(xx>79)&(yy>132)&(owner==2))
        assign('Spiral',(xx>238)&(yy>90)&(yy<119)&(owner!=0))
        assign('Core',(xx>129)&(yy>126)&(owner==1))
    else:
        assign('Air',before([(30,48),(56,58),(86,79),(115,87),(136,88),(151,83),(182,73),
                              (210,84),(221,84),(235,51),(315,50)]))
        assign('Thread',region([(196,165),(212,144),(230,143),(255,151),(282,128),
                                  (337,133),(336,216),(266,217),(265,191),(248,173),(200,185)]))
        assign('Wave',region([(128,111),(153,115),(168,114),(189,106),(209,94),(233,78),
                               (251,73),(292,82),(308,110),(279,151),(258,153),(253,171),
                               (246,180),(257,174),(262,209),(226,204),(216,159),(221,151),
                               (225,135),(211,126),(193,130),(167,141),(141,138)]))
        assign('Spiral',region([(16,74),(22,99),(34,122),(50,138),(71,131),(93,113),
                                 (112,101),(133,96),(150,102),(161,115),(162,138),(154,152),
                                 (181,153),(188,173),(126,174),(115,152),(89,147),(77,162),
                                 (36,167),(13,126)]))
        assign('Thread',(xx>=266)&(yy>145))
        assign('Air',(xx<115)&before([(26,52),(48,54),(76,67),(94,74),(115,76)]))
        assign('Core',(xx>118)&(xx<204)&(yy>72)&(owner==0)&~candidate(1))
        assign('Core',(xx<108)&(yy>141)&(owner!=4))
        assign('Air',(xx>208)&(xx<237)&(yy<82))
        assign('Air',(xx>180)&(xx<210)&(yy<73))
        assign('Wave',(xx>227)&(xx<304)&(yy<132)&(owner!=0))
        assign('Thread',(xx>242)&(yy>134)&(owner==2))
        assign('Thread',(xx>266)&(yy>=142))
        assign('Thread',(xx>253)&(yy>=157)&(yy<175))
        assign('Wave',(xx>=162)&(xx<251)&(yy<145)&(yy>=104)&(owner==1))
        assign('Spiral',(xx<112)&(yy>143))
    return owner

def remove_specks(owner,alpha):
    # Reassign only small islands touching a larger opaque lock, preserving free wisps.
    for index in range(5):
        mask=(owner==index)&(alpha>=80)
        ids,count=ndi.label(mask,np.ones((3,3)))
        sizes=np.bincount(ids.ravel())
        small=mask&(sizes[ids]<35)
        other=(owner!=index)&(alpha>=170)
        dist,where=ndi.distance_transform_edt(~other,return_indices=True)
        tiny=small&(dist<4)
        owner[tiny]=owner[tuple(where[:,tiny])]
    return owner

def ribbon(shape,points,widths):
    # Use artist-placed cross sections only on the hidden side of a lock.
    mask=np.zeros(shape,np.uint8)
    for i,(p,q) in enumerate(zip(points,points[1:])):
        for u in np.linspace(0,1,65):
            centre=tuple(np.rint((1-u)*np.array(p)+u*np.array(q)).astype(int))
            cv2.circle(mask,centre,round((1-u)*widths[i]+u*widths[i+1]),255,-1)
    return mask/255.

# Half widths of hidden continuations. All visible edges come from the aligned illustration.
WIDTHS={
    'L':[[12,10,4,4,6,6,4],[9,13,13,9,6,1,0],[19,24,24,24,17,12,4],[12,17,15,14,17,20,6],[10,13,11,14,15,10,2]],
    'B':[[10,8,9,5,4,5,1],[10,10,7,6,4,3,1],[15,19,16,15,9,9,2],[9,12,15,11,10,8,1],[10,8,9,9,9,5,2]],
    'R':[[9,8,8,4,2,3,1],[13,16,15,12,7,5,2],[18,25,25,21,19,10,6],[12,12,14,13,15,12,2],[9,11,7,9,12,7,2]]
}
# The candidate order differs between the rear drawing and the two profiles.
RETURNS={'L':[1,2,3,3,4],'B':[1,2,3,3,4],'R':[1,2,3,3,4]}

def drawing(view):
    x0,y0,w,h=box(view)
    layers=json.loads((OLD/'Art/slots.json').read_text())
    base=Image.new('RGBA',(w,h))
    overlap=np.zeros((h,w),np.uint8)
    for r in layers:
        if r['view']!=view:
            continue
        name=r['name']
        if name not in ('Hair.Trail','Hair.Curl','Bodice','Head','Hip','Sleeve.Far','Arm.Far'):
            continue
        x,y=r['rect'][:2]
        plate=Image.new('RGBA',(w,h))
        plate.alpha_composite(Image.open(OLD/r['source']),(x-x0,y-y0))
        if name in ('Hair.Trail','Hair.Curl'):
            base.alpha_composite(plate)
            if name=='Hair.Curl':
                near=np.asarray(plate)
        else:
            overlap=np.maximum(overlap,np.asarray(plate)[:,:,3])
    original=np.asarray(base)
    returns=[np.asarray(Image.open(CANDIDATES/f'{view}_split-{i}.png').convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)) for i in range(1,5)]
    owner=remove_specks(split(view,original,returns),original[:,:,3])
    owner[(overlap>0)&(near[:,:,3]>10)&(owner<3)]=NAMES.index('Spiral')
    order=('Thread','Air','Core','Wave','Spiral')
    z=np.array([order.index(lock) for lock in NAMES])[owner]
    written={}
    for lock in order:
        i=NAMES.index(lock)
        own=(owner==i)&(original[:,:,3]>0)
        ink=own&(original[:,:,3]>138)
        behind=z>order.index(lock)
        dist,nearest=ndi.distance_transform_edt(~ink,return_indices=True)
        ref=original[tuple(nearest)][:,:,:3].astype(float)
        path=PATHS[view][lock]
        # Underpainting follows the ink. These two final rig joints sit lower to
        # balance the thickness of the turning hook and must not move the paint.
        if view=='R' and lock=='Wave':path=path[:4]+[(223,97),(259,114)]+path[6:]
        if view=='R' and lock=='Spiral':path=path[:4]+[(130,109),(150,133)]+path[6:]
        guide=ribbon((h,w),path,WIDTHS[view][i])
        # Keep only the continuation connected to the intended lock, even if the model
        # handed back the neighbouring curl as part of the same layer.
        j=RETURNS[view][i]-1
        nano=returns[j]
        radius=ndi.distance_transform_edt(guide==0)
        supported=(radius<8)&(nano[:,:,3]>110)
        expanded=np.maximum(guide,supported*(nano[:,:,3]/255))
        hidden=behind&(original[:,:,3]>240)
        cover=np.maximum(expanded,np.clip((6.0-dist)/2.5,0,1))*hidden
        if lock=='Core':
            cover=np.maximum(cover,hidden*np.clip((13-dist)/6,0,1))
        cover=ndi.gaussian_filter(cover,1.1)*hidden
        # Lift individual contours and keep a single continuous back where possible.
        alpha=np.where(own,original[:,:,3],np.rint(255*cover)).astype('u1')
        fade=np.clip((dist-1.3)/4.5,0,1)[:,:,None]
        source=nano[:,:,:3].astype(float)
        strength=(nano[:,:,3]/255.)[:,:,None]
        sampled=ndi.gaussian_filter(source*strength,[1.35,1.35,0])/np.maximum(.001,ndi.gaussian_filter(strength,[1.35,1.35,0]))
        strong=(nano[:,:,3]>206)[:,:,None]
        muted=ndi.gaussian_filter(np.minimum(ref,[184,143,207]),[2.4,2.4,0])
        fill=np.where(strong,sampled,muted)
        tint=np.array([131,94,162]) if lock=='Core' else np.array([170,130,191])
        fill=fill*.62+tint*.38
        fill=np.minimum(fill,[166,124,196]) if lock=='Core' else np.clip(fill*.95,0,255)
        rgb=np.uint8(np.rint(ref*(1-fade)+fill*fade))
        rgb[own]=original[own,:3]
        # Discard isolated hidden slivers. Visible painted filaments stay attached to their
        # own curl, including the subpixel tip of a whip-like strand.
        labels,_=ndi.label(alpha>35,np.ones((3,3)))
        sizes=np.bincount(labels.ravel())
        keep=labels==1+int(np.argmax(sizes[1:]))
        support=ndi.binary_dilation(keep,iterations=2)
        alpha[~support&~own]=0
        result=np.dstack((rgb,alpha));result[alpha==0]=0
        if lock in ('Spiral','Wave'):
            # Restore the shoulder-facing edge of the original lock. The tail behind
            # the shoulder has a different outline and should stay behind it.
            at_shoulder=(overlap>0)&own
            result[at_shoulder]=near[at_shoulder]
        written[lock]=result
    from contours import finish
    finish(view,written,returns,original)
    return written,original

if __name__=='__main__':
    for view in 'LBR':
        x0,y0,w,h=box(view)
        group,original=drawing(view)
        merged=Image.new('RGBA',(w,h))
        for lock,pixels in group.items():
            im=Image.fromarray(pixels)
            merged.alpha_composite(im)
        diff=np.abs(original.astype(float)-np.array(merged))
        print(view, 'combined MAE',round(diff.mean(),4))

