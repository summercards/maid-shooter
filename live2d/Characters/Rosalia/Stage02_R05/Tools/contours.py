"""Conform the returned curls to the overlap lines in the three registered drawings."""
import cv2
import numpy as np
from scipy import ndimage as ndi

def sat(a):
    u=np.clip(a,0.,1.)
    return u*u*(3.-2.*u)

def mix(a,b,weight):
    # A premultiplied dissolve between alternative inks of the same strand.
    wa=(1-weight)*a[:,:,3]
    wb=weight*b[:,:,3]
    alpha=wa+wb
    rgb=(wa[:,:,None]*a[:,:,:3]+wb[:,:,None]*b[:,:,:3])/np.maximum(alpha[:,:,None],.001)
    return np.rint(np.dstack((rgb,alpha))).clip(0,255).astype('u1')

def clipped(a,mask):
    result=a.copy()
    result[:,:,3]=np.rint(result[:,:,3]*mask)
    return result

def under(a,b):
    top=b[:,:,3]/255.
    lower=a[:,:,3]/255.*(1-top)
    total=top+lower
    rgb=(b[:,:,:3]*top[:,:,None]+a[:,:,:3]*lower[:,:,None])/np.maximum(.0001,total[:,:,None])
    return np.uint8(np.rint(np.dstack((rgb,total*255))))

def finish(view,art,models,original):
    y,x=np.indices(original.shape[:2],dtype=float)
    def line(points):
        return np.interp(x,*np.array(points).T)
    def replace(name,ink,mask):
        art[name]=mix(art[name],ink,mask)
    def limit(name,mask):
        art[name]=clipped(art[name],mask)
    clear=np.zeros_like(original)
    air,thread,large,small=models
    if view=='L':
        # Keep the full turns of the two flyaways behind the heavy mass.
        replace('Air',air,np.maximum(sat((263-x)/27),sat((y-81)/13)*sat((346-x)/52)))
        replace('Thread',thread,sat((295-x)/32))
        limit('Core',sat((y-line([(70,150),(120,142),(177,150),(239,126),(298,123),(371,75)]))/7))
        limit('Core',sat((x-117)/24))
        # Under the waist bow the source ends at a straight occlusion. Close that
        # edge into a swept return using ink from the adjoining, intact section.
        wave=art['Wave']
        progress=np.clip((y-166)/46,0.,1.)
        bend=29*progress**2.65
        width=1-.99*progress**2.15
        mx=(97+(x-97-bend)/width).astype('f')
        my=(166+23*np.sin(progress*np.pi/2)).astype('f')
        a=wave[:,:,3]/255.
        data=np.dstack((wave[:,:,:3]*a[:,:,None],a))
        v=cv2.remap(data,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        profile=sat((115-mx)/4)*sat((212-y)/2)
        ink=v[:,:,:3]/np.maximum(.0001,v[:,:,3:])
        shaded=ink*(1-.24*progress[:,:,None]**2)
        tip=np.uint8(np.rint(np.dstack((shaded,v[:,:,3]*profile*255))).clip(0,255))
        replace('Wave',tip,sat((y-166)/7)*sat((141-x)/11))
        # Use the model's upper edge to finish the light foreground ribbon.
        replace('Spiral',small,sat((278-x)/46)*sat((y-122)/29))
        limit('Wave',sat((y-line([(240,56),(258,87),(289,97),(316,91),(357,76),(386,80)]))/6))
    elif view=='B':
        replace('Thread',thread,sat((245-x)/37))
        keep_arc=sat((x-107)/8)*sat((185-x)/10)*sat((line([(114,87),(140,80),(152,78),(176,84)])-y)/2)
        replace('Air',original,keep_arc)
        replace('Wave',large,sat((147-x)/28))
        # Preserve the original light, two-part top loop, including its lower hairline.
        limit('Air',sat((line([(70,96),(114,100),(142,92),(163,79),(188,90),(229,92),(278,109)])-y)/2))
        limit('Core',sat((x-89)/20))
        limit('Wave',sat((line([(115,230),(138,157),(159,124),(197,128),(242,130)])-y)/5))
    else:
        replace('Air',air,sat((x-78)/38))
        # The moving top loop must not take the highlight of the lower lock with it.
        crest=line([(116,89),(136,87),(148,84),(174,74),(188,68),(200,67),(210,70),(218,76),(243,94)])
        replace('Core',clipped(large,sat((y-crest+2)/3)),sat((x-107)/23)*sat((102-y)/14))
        limit('Core',sat((line([(0,250),(155,175),(190,156),(210,145),(218,121),(229,85)])-y)/6))
        limit('Core',sat((228-x)/12))
        low=line([(132,152),(165,153),(182,156),(201,148),(217,148),(229,140)])
        # Retain the underside of the deep lock, without the two free hooks below it.
        replace('Core',original,sat((x-153)/14)*sat((y-108)/17)*sat((low-y)/4)*sat((227-x)/8))
        limit('Core',np.maximum(sat((low-y+2)/4),sat((173-x)/11)))
        # Keep the small inward curl on the main wave. Its far neighbour has its own
        # underpainting, so the two can part without exposing a copied curl.
        top=line([(140,129),(166,120),(185,108),(204,96),(217,85),(235,74),(256,65)])
        main=clipped(large,sat((y-top+4)/5)*np.maximum(sat((x-179)/15),sat((149-y)/9)))
        replace('Wave',main,sat((x-157)/30))
        limit('Wave',np.maximum(sat((x-125)/14),sat((y-93)/7)))
        # Bridge the occluded arc with actual colours sampled along its return.
        from scipy.interpolate import PchipInterpolator
        middle=PchipInterpolator([122,158,191,218,239,261,279,293],[98,117,138,158,165,156,150,154])(np.clip(x,122,293))
        radius=line([(122,13),(163,13),(198,8),(228,10),(256,9),(273,7),(289,0)])
        u=(y-middle)/np.maximum(radius,.25)
        sourcex=(272+(x-210)*.17).astype('f')
        sourcey=(151+np.clip(u,-1,1)*5).astype('f')
        tint=cv2.remap(thread[:,:,:3],sourcex,sourcey,cv2.INTER_LINEAR)
        brush=np.float32([158,118,189])-.45*np.clip((x-218)[:,:,None],-28,21)-u.clip(-1,1)[:,:,None]*22
        shade=sat((x-228)/49)*.79
        rgb=brush*(1-shade[:,:,None])+tint*shade[:,:,None]
        paint=np.uint8(np.dstack((np.clip(rgb,0,255),255*sat((radius-np.abs(y-middle)+1)/2)*sat((289-x)/8))))
        end=clipped(thread,sat((x-256)/12)*sat((y-line([(248,169),(269,148),(280,140),(295,129)]))/3))
        replace('Thread',under(paint,end),sat((x-129)/29))
        limit('Spiral',np.maximum(sat((161-y)/8),sat((177-x)/11)))
    for name,a in art.items():
        a[a[:,:,3]<10]=0
        # Remove islands without their own root. Fine, anti-aliased linework stays.
        labels,_=ndi.label(a[:,:,3]>0,np.ones((3,3)))
        areas=np.bincount(labels.ravel())
        a[areas[labels]<110]=0
        a[a[:,:,3]==0]=0

