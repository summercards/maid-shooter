"""Register the segmentation guides, resolve visible ownership, and paint small occlusion overlaps."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from xml.etree import ElementTree as ET
import io, json
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from regions import SHAPES, HAIR, ORDER, ANCHORS

P=Path(__file__).resolve().parents[1];A=P/'Art';C=A/'Candidates';D=P/'Review/Checks'
SIZE=(1672,941)
NAMES=['Background']+ORDER
ID={name:i for i,name in enumerate(NAMES)}
PALETTE=np.array([[0,0,0],[0,255,255],[0,122,0],[255,255,0],[255,120,0],[255,0,0],[255,0,255],[0,0,255],[255,255,255],[0,255,0]],np.float32)
COLORS=np.array([[0,0,0]]+[[int(x) for x in cv2.cvtColor(np.uint8([[[int((i*59)%180),148+(i%4)*20,192+(i%3)*27]]]),cv2.COLOR_HSV2RGB)[0,0]] for i in range(1,len(NAMES))],np.uint8)


def poly(s):
    return np.array([[int(a) for a in p.split(',')] for p in s.split()],np.int32)


def bbox(mask):
    x,y,w,h=cv2.boundingRect(mask.astype('uint8'))
    return (x,y,x+w,y+h)


def warp_rgba(pic,mat,size):
    f=pic.astype(np.float32)
    f[:,:,:3]*=f[:,:,3:4]/255
    f=cv2.warpAffine(f,mat,size,flags=cv2.INTER_LINEAR)
    f[:,:,:3]=np.clip(f[:,:,:3]*255/np.maximum(f[:,:,3:4],.0001),0,255)
    out=np.uint8(np.rint(f));out[out[:,:,3]==0,:3]=0
    return out


def default_regions(view,shape):
    h,w=shape
    owner=np.full(shape,ID['Bodice'],np.uint8)
    for name,pts in SHAPES[view]:
        if name=='Skirt.Outer':name='Skirt.Outer.L'
        cv2.fillPoly(owner,[poly(pts)],ID[name])
    return owner


def square_to_raw(view,img):
    if view=='B':return img
    meta=json.loads((C/f'{view}_clean.json').read_text())
    x,y,x1,y1=meta['source_box'];u,v,w,h=meta['input_box']
    if view=='L':ow,oh=1670,941
    else:ow,oh=1086,1448
    m=np.float32([[(x1-x)/w,0,x-u*(x1-x)/w],[0,(y1-y)/h,y-v*(y1-y)/h]])
    return cv2.warpAffine(img,m,(ow,oh),flags=cv2.INTER_NEAREST)


def registered_guides(view,pic,owner):
    y,x=np.indices(owner.shape)
    h,w=owner.shape;active=pic[:,:,3]>16
    stats={}
    if view!='B':
        hint=np.array(Image.open(C/f'{view}_regions.png').convert('RGB'),np.float32)
        # Assign the nine response colours including two distinct greens.
        dist=np.stack([np.sum((hint-c)**2,axis=2) for c in PALETTE],axis=2)
        sem=square_to_raw(view,np.argmin(dist,axis=2).astype('uint8'))
        fg=sem>0
        stats['semantic_silhouette_iou']=round(float((fg&active).sum()/(fg|active).sum()),4)
        cuts=(1019 if view=='L' else 651)
        shoes=sem==8;legs=sem==7
        owner[legs&(x<cuts)]=ID['Leg.L'];owner[legs&(x>=cuts)]=ID['Leg.R']
        owner[shoes&(x<cuts)]=ID['Shoe.L'];owner[shoes&(x>=cuts)]=ID['Shoe.R']
        sk=sem==6
        keep=np.isin(owner,[ID[n] for n in ('Waist.Bow','Skirt.Lining','Hip')])
        owner[sk&~keep]=ID['Skirt.Outer.L']
        # Only keep skirt lining behind the legs and at the exposed far hem.
        mid=(x>972)&(x<1115)&(y>380) if view=='L' else (x>460)&(x<865)&(y>535)
        owner[sk&(owner==ID['Skirt.Lining'])&~mid]=ID['Skirt.Outer.L']
        owner[sem==9]=ID['Prop']
        owner[(sem==5)&~np.isin(owner,[ID['UpperArm'],ID['Head']])]=ID['Bodice']
        arm=(sem==4)
        armids=[ID[n] for n in ('Hand.Far','Hand.Near','UpperArm','Arm.Far','Sleeve.Near','Sleeve.Far')]
        owner[arm&~np.isin(owner,armids)]=ID['Sleeve.Near']
        face=(sem==3)&((y<247 if view=='L' else y<323))
        owner[face]=ID['Head']
        # For the left view the source sleeve exposes the upper arm in yellow.
        if view=='L':owner[(sem==3)&(y>=247)&(x<1310)]=ID['UpperArm']
        hair_hint=square_to_raw(view,np.array(Image.open(C/f'{view}_hair.png').convert('RGBA')))[:,:,3]
        hair=(sem==1)|(sem==2)
        src=pic.astype(np.int16)
        lavender=(src[:,:,2]-src[:,:,1]>7)&(src[:,:,2]-src[:,:,0]>-26)
        hair|=(hair_hint>150)&lavender&(sem!=9)&(sem!=4)&(sem!=6)
        rose=sem==2
    else:
        bands=[np.array(Image.open(C/f'B_split-{i}.png').convert('RGBA')) for i in range(1,5)]
        # Select the registered plate that actually matches the visible texel, using the hand
        # trace when similar colours occur at an overlap or on the small gold pendant.
        errs=np.stack([np.abs(b[:,:,:3].astype('int16')-pic[:,:,:3]).mean(2)+(b[:,:,3]<110)*350 for b in bands],axis=2)
        best=np.argmin(errs,axis=2);trust=errs.min(2)<29
        skirt=(best==1)&trust&(y>265)
        owner[skirt&np.isin(owner,[ID['Leg.L'],ID['Leg.R'],ID['Hip'],ID['Bodice'],ID['UpperArm'],ID['Sleeve.Near']])]=ID['Skirt.Outer.L']
        leg=(best==0)&trust&(y>=370)&(y<774)
        owner[leg&(x<451)&(y>399)]=ID['Leg.L'];owner[leg&(x>=451)&(y>398)]=ID['Leg.R']
        hair_hint=np.array(Image.open(C/'B_hair.png'))[:,:,3]
        src=pic.astype(np.int16); hair=(bands[2][:,:,3]>120)&((src[:,:,2]-src[:,:,1]>3)|(y<190))&(best==2)
        hair|=(hair_hint>200)&(src[:,:,2]-src[:,:,0]>-18)&(src[:,:,2]-src[:,:,1]>7)&(y<286)
        rose=np.zeros((h,w),np.uint8);cv2.fillPoly(rose,[poly(HAIR[view]['bow'])],1);rose=rose.astype(bool)&hair
        stats['four_registered_plates']=True
    # Split the hair on its painted direction. Use distinct head, fringe, lower curl and rose attachments.
    hx,hy=HAIR[view]['head'];crown=(x>(hx-56)) if view in 'LB' else (x<(hx+73))
    owner[hair&crown]=ID['Hair.Crown'];owner[hair&~crown]=ID['Hair.Trail']
    pts=sorted(HAIR[view]['seam'])
    line=np.interp(np.arange(w),[i[0] for i in pts],[i[1] for i in pts])
    owner[hair&~crown&(y>line[None,:])]=ID['Hair.Curl']
    front=np.zeros((h,w),np.uint8);cv2.fillPoly(front,[poly(HAIR[view]['front'])],1)
    owner[hair&(front>0)]=ID['Hair.Fringe'];owner[rose]=ID['Hair.Rose']
    split_x={'L':1032,'B':452,'R':696}[view]
    split=split_x+({'L':.47,'B':-.15,'R':-.37}[view])*(y-ANCHORS[view]['Hem'][1])
    owner[(owner==ID['Skirt.Outer.L'])&(x>split)]=ID['Skirt.Outer.R']
    # Only the visible gold chain and pendant texels get their own foreground layer.
    if view in 'BR':
        rgb=pic[:,:,:3].astype('int16');rr,gg,bb=rgb.transpose((2,0,1))
        roi=(x>500)&(x<699)&(y>379)&(y<500) if view=='R' else (x>292)&(x<556)&(y>249)&(y<326)
        gold=roi&(rr>106)&(gg>bb+6)&(rr>gg+4)&(gg>74)
        allowed=np.isin(owner,[ID['Skirt.Outer.L'],ID['Skirt.Outer.R'],ID['Waist.Bow'],ID['Bodice']])
        gold=cv2.dilate((gold&allowed).astype('uint8'),np.ones((3,3),np.uint8))>0
        owner[gold&allowed]=ID['Chain']
    # Tighten ambiguous hand-drawn edges onto the local ink, with stable part interiors as seeds.
    markers=np.zeros((h,w),np.int32)
    for k in range(1,len(NAMES)):
        m=(owner==k)&active
        erode=1 if NAMES[k] in ('Chain','Hand.Far','Hand.Near','Hair.Rose','Prop') else 3
        inside=cv2.erode(m.astype('uint8'),np.ones((2*erode+1,2*erode+1),np.uint8)).astype(bool)
        if inside.any():markers[inside]=k
    markers[~cv2.dilate(active.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)]=len(NAMES)
    res=cv2.watershed(cv2.GaussianBlur(pic[:,:,:3],(3,3),.8),markers)
    trusted=(res>0)&(res<len(NAMES))&active
    owner[trusted]=res[trusted]
    # Enforce the local anatomical support of each plate, then recover its fine outline
    # from the nearest retained label. This removes stray response colours at remote shoes.
    domains = {
      'L':{'Bodice':(1040,224,1266,405),'Head':(1192,119,1390,260),'Sleeve.Near':(1223,293,1418,448),'Hair.Rose':(1178,52,1344,211),'Hair.Crown':(1204,62,1390,246),'Hair.Fringe':(1250,91,1395,258),'UpperArm':(1195,222,1313,349),'Skirt.Lining':(837,289,1229,520),'Skirt.Outer':(841,239,1233,485),'Shoe.L':(728,751,847,931),'Shoe.R':(1294,748,1429,933),'Leg.L':(745,317,1037,820),'Leg.R':(1012,326,1380,818),'Prop':(1292,220,1533,352),'Arm.Far':(1331,290,1460,391),'Sleeve.Far':(1321,290,1464,393),'Hair.Trail':(885,78,1252,280),'Hair.Curl':(890,105,1250,288)},
      'R':{'Bodice':(363,295,650,510),'Head':(369,159,550,327),'Sleeve.Near':(208,371,409,548),'Hair.Rose':(424,96,631,281),'Hair.Crown':(345,93,532,313),'Hair.Fringe':(343,115,456,320),'UpperArm':(303,299,470,453),'Skirt.Lining':(437,440,927,676),'Skirt.Outer':(434,354,926,667),'Shoe.L':(200,1091,422,1336),'Shoe.R':(734,1050,934,1272),'Leg.L':(282,478,708,1151),'Leg.R':(622,478,918,1121),'Prop':(101,266,436,416),'Arm.Far':(232,352,433,479),'Hair.Trail':(499,148,949,422),'Hair.Curl':(500,162,950,422)},
      'B':{'Bodice':(373,186,572,305),'Head':(428,134,597,224),'Sleeve.Near':(550,265,636,373),'Hair.Rose':(398,76,574,204),'Hair.Crown':(432,87,602,211),'Hair.Fringe':(528,101,608,218),'UpperArm':(517,194,608,308),'Skirt.Lining':(267,318,631,465),'Skirt.Outer':(266,244,635,461),'Shoe.L':(181,793,282,950),'Shoe.R':(738,771,838,930),'Leg.L':(198,354,453,831),'Leg.R':(464,356,811,825),'Hair.Trail':(244,98,473,282),'Hair.Curl':(244,109,489,291)}
    }[view]
    for i,name in enumerate(NAMES[1:],1):
        key='Skirt.Outer' if name.startswith('Skirt.Outer') else name
        bounds=domains.get(key)
        if bounds is None:
            shape=next((pts for n,pts in SHAPES[view] if n==name),None)
            if shape is not None:
                ring=poly(shape);bounds=(*tuple(ring.min(0)-3),*tuple(ring.max(0)+3))
        if bounds is not None:
            ax,ay,bx,by=bounds
            owner[(owner==i)&((x<ax)|(x>bx)|(y<ay)|(y>by))]=0
    if view=='L':
        shorts=np.zeros_like(owner);cv2.fillPoly(shorts,[poly(dict(SHAPES[view])['Hip'])],1)
        rr,gg,bb=pic[:,:,:3].transpose(2,0,1)
        owner[(shorts>0)&(rr<167)&(bb.astype(int)-gg>8)&np.isin(owner,[ID['Leg.L'],ID['Leg.R'],ID['Skirt.Lining']])]=ID['Hip']
    if view=='B':
        # The center design reveals one ear below the side lock. Pin its skin and
        # earring to the head instead of allowing the free fringe to pull them.
        rr,gg,bb=pic[:,:,:3].astype('int16').transpose(2,0,1)
        ear=np.zeros_like(owner);cv2.fillPoly(ear,[poly('547,166 570,158 567,183 564,204 545,203 537,196')],1)
        neck=np.zeros_like(owner);cv2.fillPoly(neck,[poly('512,189 539,186 553,196 550,205 525,209 507,206')],1)
        owner[((ear>0)|(neck>0))&(rr>bb+4)&(rr>75)]=ID['Head']
    # Retain only components with a real footprint, including small disconnected ornament links.
    owner[pic[:,:,3]<40]=0
    for i,name in enumerate(NAMES[1:],1):
        n,lab,st,_=cv2.connectedComponentsWithStats((owner==i).astype('uint8'))
        if n<=1:continue
        threshold=3 if name=='Chain' else max(12,min(110,int(st[1:,4].max()*.03)))
        tiny=np.flatnonzero((st[:,4]<threshold)&(np.arange(n)>0))
        if len(tiny):owner[np.isin(lab,tiny)]=0
    invalid=(pic[:,:,3]>0)&(owner==0)
    near=nd.distance_transform_edt(owner==0,return_distances=False,return_indices=True)
    owner[invalid]=owner[near[0][invalid],near[1][invalid]]
    owner[pic[:,:,3]==0]=0
    return owner,stats


def contact(mask,x0,x1):
    ys,xs=np.nonzero(mask[:,x0:x1]);low=int(ys.max())
    return (float(np.median(xs[ys>=low-3]))+x0,low)


def registration(view,pic):
    old=np.array(Image.open(D/f'V091_{view}.png').convert('RGBA'))[:,:,3]>127
    enabled=pic[:,:,3]>127;cut={'L':1070,'B':505,'R':600}[view]
    q0,q1=contact(enabled,0,cut),contact(enabled,cut,pic.shape[1])
    t0,t1=contact(old,0,985),contact(old,985,1672)
    sy={'L':.944,'B':1.0,'R':.669}[view]
    sx=(t1[0]-t0[0])/(q1[0]-q0[0])
    shear=(t1[1]-t0[1]-sy*(q1[1]-q0[1]))/(q1[0]-q0[0])
    mat=np.float32([[sx,0,t0[0]-sx*q0[0]],[shear,sy,t0[1]-shear*q0[0]-sy*q0[1]]])
    # A sloped, broad platform sole can shift its lowest four-row median when rasterized.
    # Calibrate the drawing against the rendered contact band before binding it to the original rig.
    for _ in range(4):
        painted=cv2.warpAffine(pic[:,:,3],mat,SIZE,flags=cv2.INTER_LINEAR)>=128
        p0,p1=contact(painted,0,985),contact(painted,985,SIZE[0])
        if max(abs(t0[0]-p0[0]),abs(t1[0]-p1[0]))<=.5:break
        gain=(t1[0]-t0[0])/(p1[0]-p0[0]);offset=t0[0]-gain*p0[0]
        mat[0,:]*=gain;mat[0,2]+=offset
    return mat


def make_ora(view,parts,merged):
    def png(im):
        b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
    outer=ET.Element('image',w=str(SIZE[0]),h=str(SIZE[1]),version='0.0.3',name='Rosalia '+view)
    stack=ET.SubElement(outer,'stack')
    with ZipFile(A/f'Rosalia_{view}.ora','w') as z:
        z.writestr('mimetype','image/openraster',compress_type=ZIP_STORED)
        for t in reversed(parts):
            src='data/'+t['name']+'.png';z.write(P/t['source'],src)
            ET.SubElement(stack,'layer',name=t['name'],src=src,x=str(t['rect'][0]),y=str(t['rect'][1]),opacity='1.0',visibility='visible')
        z.writestr('stack.xml',ET.tostring(outer,encoding='utf-8'),compress_type=ZIP_DEFLATED)
        z.writestr('mergedimage.png',png(merged));im=merged.copy();im.thumbnail((256,256));z.writestr('Thumbnails/thumbnail.png',png(im))


def build(view):
    pic=np.array(Image.open(A/f'Poses/{view}_source.png').convert('RGBA'))
    native,stats=registered_guides(view,pic,default_regions(view,pic.shape[:2]))
    mat=registration(view,pic)
    pose=warp_rgba(pic,mat,SIZE);alpha=pose[:,:,3]
    own=cv2.warpAffine(native,mat,SIZE,flags=cv2.INTER_NEAREST)
    own[alpha==0]=0
    missing=(alpha>0)&(own==0)
    yy,xx=nd.distance_transform_edt(own==0,return_distances=False,return_indices=True)
    own[missing]=own[yy[missing],xx[missing]]
    Image.fromarray(pose).save(A/f'Poses/{view}.png')
    Image.fromarray(np.dstack((COLORS[own],alpha))).save(A/f'Poses/{view}_Ownership.png')
    parts=[];rest=Image.new('RGBA',SIZE)
    folder=A/'Layers'/view;folder.mkdir(exist_ok=True)
    mapped=lambda xy:[round(float(v),3) for v in mat@np.array([*xy,1])]
    anchors={n:mapped(xy) for n,xy in ANCHORS[view].items()}
    exemplar=None
    if view=='B':
        exemplar={i:warp_rgba(np.array(Image.open(C/f'B_split-{i}.png').convert('RGBA')),mat,SIZE) for i in range(1,5)}
    for i,name in enumerate(NAMES[1:],1):
        mask=own==i
        if mask.sum()<12:continue
        x0,y0,x1,y1=bbox(mask);x0=max(0,x0-26);x1=min(SIZE[0],x1+26);y0=max(0,y0-26);y1=min(SIZE[1],y1+26)
        region=np.s_[y0:y1,x0:x1];local=mask[region];pix=pose[region].copy();ix=own[region]
        dist,closest=nd.distance_transform_edt(~local,return_indices=True)
        radius=5 if name in ('Chain','Hair.Rose','Prop','Shoe.L','Shoe.R') else 16 if name.startswith(('Leg','Hair','Skirt')) else 12
        ext=(dist>0)&(dist<=radius)&(ix>i)&(pix[:,:,3]==255)
        inner=cv2.erode(local.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
        if not inner.any():inner=local
        near=nd.distance_transform_edt(~inner,return_distances=False,return_indices=True)
        ry,rx=np.indices(local.shape)
        sy=np.clip(np.rint(near[0]+.60*(near[0]-ry)).astype(int),0,local.shape[0]-1)
        sx=np.clip(np.rint(near[1]+.60*(near[1]-rx)).astype(int),0,local.shape[1]-1)
        valid=local[sy,sx];sy=np.where(valid,sy,near[0]);sx=np.where(valid,sx,near[1])
        colours=pix[sy,sx,:3]
        if exemplar:
            plate=1 if name.startswith(('Leg','Shoe','Hip')) else 3 if name.startswith(('Hair','Head')) else 4 if name.startswith(('UpperArm','Sleeve','Hand')) else 2
            alt=exemplar[plate][region];good=ext&(alt[:,:,3]>249)
            colours[good]=alt[good,:3]
        pix[ext,:3]=colours[ext];pix[ext,3]=255;pix[~(local|ext)]=0
        tight=bbox(pix[:,:,3]);l,t,r,b=tight;layer=Image.fromarray(pix[t:b,l:r]);x=x0+l;y=y0+t
        dest=folder/(name+'.png');layer.save(dest)
        source_mask=np.uint8(local[t:b,l:r])*255
        # Three values distinguish empty, hidden underpaint and visible ownership at native review scale.
        source_mask[(ext[t:b,l:r])]=120
        Image.fromarray(source_mask).save(folder/(name+'_mask.png'))
        rest.alpha_composite(layer,(x,y))
        parts.append(dict(view=view,name=name,rect=[x,y,r-l,b-t],rank=i,color=COLORS[i].tolist(),source=str(dest.relative_to(P)),visible_px=int(mask.sum()),lap_px=int(ext.sum()),lap_limit=radius))
    rest.save(D/f'{view}_reassembled.png')
    delta=np.abs(np.array(rest).astype(int)-pose.astype(int))
    stats.update(affine=mat.tolist(),bbox=bbox(alpha>=128),max_rest_rgba_difference=int(delta.max()),visible_rest_rgb_mae=round(float(delta[alpha>127,:3].mean()),5),rest_alpha_max=int(delta[:,:,3].max()),parts=len(parts))
    make_ora(view,parts,rest)
    print(view,stats,flush=True)
    return parts,anchors,stats

if __name__=='__main__':
    allparts=[];piv={};reports={}
    for view in 'LBR':
        group,piv[view],reports[view]=build(view);allparts.extend(group)
    (A/'parts.json').write_text(json.dumps(allparts,ensure_ascii=False,indent=2))
    (A/'pivots.json').write_text(json.dumps(piv,indent=2))
    (D/'分件拼回.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
