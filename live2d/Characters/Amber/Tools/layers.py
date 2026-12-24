"""Freeze trace ownership, extend behind the nearer layer and prove reconstruction."""
from source import *
from cuts import *
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import colorsys, io, xml.etree.ElementTree as ET
A=P/'Art';C=D/'Checks'
def dump(img):
 f=io.BytesIO();img.save(f,format='PNG');return f.getvalue()
def sheet(v,parts):
 panel=Image.new('RGB',(1400,((len(parts)+5)//6)*258),(35,40,54));d=ImageDraw.Draw(panel);font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',13)
 for i,it in enumerate(parts):
  a=Image.open(P/it['file']);a.thumbnail((215,218));x=i%6*233;y=i//6*258
  d.rectangle((x,y,x+229,y+253),fill=(47,55,69));panel.paste(a,(x+(229-a.width)//2,y+(220-a.height)//2),a.getchannel('A'));d.text((x+12,y+228),it['name']+'  '+str(it['rect'][2:]),font=font,fill='#c1e3df')
 panel.save(C/(v+'_parts.jpg'),quality=95)
def split(v,offset):
 full=np.array(Image.open(S/(v+'.png')));x0=crop_left[v]-8;a=full[:,x0:];h,w=a.shape[:2]
 core=a[:,:,3];labels=np.zeros((h,w),'uint8')
 specs=cuts[v]
 for i,(name,group,lap,line) in enumerate(specs,1):
  m=np.zeros((h,w),'uint8')
  if line=='rest':m[:]=1
  else:cv2.fillPoly(m,[np.fromstring(line,sep=' ',dtype='int32').reshape(-1,2)+[8,0]],1)
  labels[(labels==0)&(m>0)&(core>0)]=i
 # Trace textile/skin edges on the actual JPEG rather than on the polygon chords.
 idx={q[0]:k for k,q in enumerate(specs,1)}
 rr,gg,bb=a[:,:,:3].astype('int16').transpose(2,0,1)
 skin=(rr-bb>24)&(rr-gg>23)&(rr>143)
 def tune(upper,lower,rad,y1,y2):
  lo=labels==idx[lower];up=labels==idx[upper];k=np.ones((rad*2+1,rad*2+1),'uint8')
  band=(cv2.dilate(lo.astype('uint8'),k)>0)&(cv2.dilate(up.astype('uint8'),k)>0)&(up|lo)&(core>200)
  band[:y1]=False;band[y2:]=False
  labels[band&skin]=idx[lower];labels[band&~skin]=idx[upper]
 for side in ['L','R']:tune('Shorts','Leg.'+side,5,300,398)
 tune('Band.L','Leg.L',5,360,460)
 # At the pouch and forearm, stroke ownership follows pigment rather than the guide chords.
 yy0,xx0=np.indices(labels.shape);xx0-=8
 if v=='B':
  z=(yy0>232)&(yy0<295)&(xx0>408)&(xx0<448)
  pale=(rr>154)&(bb>106)&((gg-bb)<43)&((rr-gg)<102)
  labels[z&pale&np.isin(labels,[idx['Bag.R'],idx['Shorts'],idx['Body']])&(xx0>413+(yy0-234)*.28)]=idx['Arm.R']
 if v=='L':
  labels[(labels==idx['Bag.L'])&(xx0<199)&(yy0>274)]=idx['Shorts']
  seam=(yy0>290+(xx0-396)*.76)&(yy0<337)&(xx0>390)&(xx0<465)
  edge=(rr<140)&(bb>gg-19)
  labels[seam&edge&(labels==idx['Shorts'])&(yy0<=295+(xx0-396)*.76)]=idx['Bag.R']
  labels[(labels==idx['Bag.R'])&(xx0>=452)&(yy0>=331)&(bb>100)]=idx['Body']
 if v=='R':
  z=(xx0>137)&(xx0<195)&(yy0>266)&(yy0<317)&(yy0<430-.78*xx0)
  light=(rr>176)&(gg>117)&(bb>100)&(rr-gg>12)&(rr-gg<94)
  labels[z&light&np.isin(labels,[idx['Palm.R'],idx['Prop']])&(yy0<424-.759*xx0)]=idx['Arm.L']
 # Reassign orphan fragments to the closest large part, preserving fine strands with the head.
 bad=np.zeros_like(labels,bool)
 for i,(name,g,lap,_) in enumerate(specs,1):
  n,o,st,_=cv2.connectedComponentsWithStats((labels==i).astype('uint8'))
  if name in ['Hair','Head']:continue
  good=np.argmax(st[1:,4])+1
  for j in range(1,n):
   if j==good:continue
   if st[j,4]<115 or name=='Leg.R':bad|=(o==j)
 if bad.any():
  ij=nd.distance_transform_edt((labels==0)|bad,return_distances=False,return_indices=True)
  labels[bad]=labels[ij[0][bad],ij[1][bad]]
 assert np.all((labels>0)==(core>0))
 candidates=[]
 for p in sorted((A/'Candidates').glob(v+'_split*.png')):
  t=cv2.resize(np.array(Image.open(p).convert('RGBA')),(W,H),interpolation=cv2.INTER_AREA)[:,x0:];candidates.append(t)
 parts=[];ids=np.zeros_like(full);ids[:,:,3]=full[:,:,3]
 is3=len(candidates)==3
 for i,(name,g,lap,line) in enumerate(specs,1):
  own=labels==i;ys,xs=np.nonzero(own);assert len(xs)>20,(v,name,len(xs))
  pad=lap+74 if name=="Body" else lap
  x=max(0,int(xs.min())-pad-3);y=max(0,int(ys.min())-pad-3);x2=min(w,int(xs.max())+pad+4);y2=min(h,int(ys.max())+pad+4)
  sl=np.s_[y:y2,x:x2];m=own[sl];col=a[sl].copy();al=col[:,:,3];l=labels[sl]
  # Underlap is restricted to opaque pixels of nearer parts. Empty silhouette stays empty.
  ds=nd.distance_transform_edt(~m);bleed=(ds<=lap)&(l<i)&(l>0)&(al==255)
  # Layers behind the hair and shoulder do not carry copies of the neighbouring outline.
  if name=='Head':bleed &= l==idx['Hair']
  if name.startswith('Arm.'):bleed &= np.isin(l,[idx[k] for k in idx if k.startswith(('Sleeve','Palm','Bag','Body'))])
  if name=='Shorts':bleed &= np.isin(l,[idx['Bag.R'],idx['Bag.L']])
  if name=='Body':
   subordinate=np.isin(l,[idx[k] for k in idx if k.startswith('Sleeve')])
   bleed |= subordinate&(al==255)
   if v=='L':
    yy,xx=np.indices(bleed.shape);xx+=x-8;yy+=y
    neck=(xx>516)&(xx<608)&(yy>204)&(yy<267)&(l==idx['Head'])&(al==255)
    bleed |= neck
  if name.startswith('Leg.'):
   bleed &= np.isin(l,[idx[k] for k in idx if k.startswith(('Shorts','Band','Sock','Leg'))])
  if v=='B' and name=='Arm.R':
   localx=np.indices(m.shape)[1]+x-8
   localy=np.indices(m.shape)[0]+y
   bleed &= ~((l==idx['Bag.R'])&((localx<413)|(localy>281+(localx-425)*.33)))
  if v=='R' and name=='Palm.R':
   localy,localx=np.indices(m.shape);localy+=y;localx+=x-8
   bleed &= ~((l==idx['Arm.L'])&((localx<166)|(localy>410-.66*localx)))
  if v=='R' and name=='Prop':
   localy,localx=np.indices(m.shape);localy+=y;localx+=x-8
   bleed &= ~((localy>275)&(localx>148)&(localx<181)&(l==idx['Arm.L']))
  er=cv2.erode((m&(al>246)).astype('uint8'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
  if not er.any():er=m.astype('uint8')
  ij=nd.distance_transform_edt(er==0,return_distances=False,return_indices=True)
  rgb=col[:,:,:3].copy();fill=cv2.GaussianBlur(rgb,(5,5),1.1)[ij[0],ij[1]]
  # Candidate groups supply concealed shirt, hair roots and upper-arm details only.
  use=np.zeros_like(bleed)
  j=g-1
  if is3 and g==4:j=2
  if len(candidates)>j and name in ['Body','Head','Arm.R','Arm.L','Prop','Shorts']:
   z=candidates[j][sl]
   err=np.max(np.abs(z[:,:,:3].astype('int16')-fill),axis=2)
   use=bleed&(z[:,:,3]>245)&(err<52)
   fill[use]=z[use,:3]
  if name=='Body':
   shirt=candidates[1][sl];ok=bleed&(shirt[:,:,3]>242)&subordinate&(shirt[:,:,0]>139)
   fill[ok]=shirt[ok,:3];use|=ok
   sel=(l==idx['Head'])|(l==idx['Hair'])
   fill[bleed&sel]=cv2.GaussianBlur(fill,(7,7),1.7)[bleed&sel]
   if v=='L':
    c0=np.clip((yy.astype('f')-209)/52,0,1)[:,:,None]
    neckcolor=(1-c0)*np.array([242,193,185])+c0*np.array([190,120,123])
    fill[neck]=neckcolor[neck];use[neck]=False
  if name.startswith('Leg.'):
   zone=bleed&((l==idx['Shorts'])|(l==idx['Band.L']))
   if zone.any():
    b=skin[sl]&m&(al==255);b=cv2.erode(b.astype('uint8'),np.ones((7,7),'uint8'))
    nn=nd.distance_transform_edt(b==0,return_distances=False,return_indices=True);tone=cv2.GaussianBlur(rgb,(5,5),1.2)[nn[0],nn[1]]
    fill[zone]=cv2.GaussianBlur(tone,(9,9),2)[zone]
  rgb[bleed]=fill[bleed]
  ch=np.where(m,al,np.where(bleed,255,0)).astype('uint8');rgb[ch==0]=0
  im=Image.fromarray(np.dstack([rgb,ch]));bx,by,ex,ey=im.getbbox()
  bx=max(0,bx-2);by=max(0,by-2);ex=min(im.width,ex+2);ey=min(im.height,ey+2);box=(bx,by,ex,ey)
  im=im.crop(box);key=v+'_'+name;file='Art/Layers/'+key+'.png';im.save(P/file)
  Image.fromarray(np.uint8(bleed)*255).crop(box).save(A/'Masks'/(key+'_patch.png'))
  Image.fromarray(np.where(m,al,0).astype('uint8')).crop(box).save(A/'Masks'/(key+'_visible.png'))
  code=[int(round(255*f)) for f in colorsys.hsv_to_rgb(((i+offset)*.618034+.18)%1,.65+.18*(i%2),.86+.12*(i%3==1))]
  ids[:,x0:,:3][own]=code
  parts.append(dict(key=key,name=name,view=v,depth=i,file=file,rect=[x0+x+bx,y+by,im.width,im.height],color=code,lap=lap,filled=int(bleed.sum()),candidate=int(use.sum()),visible=int(m.sum()),candidate_group=g))
 idim=Image.fromarray(ids);idim.save(A/(v+'_ID.png'));sheet(v,parts)
 out=Image.new('RGBA',(W,H));check=Image.new('RGBA',(W,H));patch=Image.new('RGBA',(W,H))
 doc=ET.Element('image',w=str(W),h=str(H),version='0.0.3',name='Amber · '+v);stack=ET.SubElement(doc,'stack')
 with ZipFile(A/(v+'.ora'),'w',compression=ZIP_DEFLATED) as z:
  z.writestr('mimetype','image/openraster',compress_type=ZIP_STORED)
  for it in parts:
   x,y,ww,hh=it['rect'];key=it['key'];t=Image.open(P/it['file'])
   group=ET.SubElement(stack,'stack',name=key,opacity='1.0',visibility='visible',isolation='isolate')
   for k in ('visible','patch'):
    mask=Image.open(A/'Masks'/(key+'_'+k+'.png'));img=t.copy();img.putalpha(mask);dest='data/'+key+'_'+k+'.png'
    z.writestr(dest,dump(img));ET.SubElement(group,'layer',name=k,opacity='1.0',visibility='visible',x=str(x),y=str(y),src=dest,**{'composite-op':'svg:src-over'})
    if k=='patch':patch.alpha_composite(Image.new('RGBA',img.size,(0,0,0,0)),(x,y));patch.paste((255,134,37,255),(x,y,x+ww,y+hh),mask)
  for it in reversed(parts):
   t=Image.open(P/it['file']);x,y=it['rect'][:2];out.alpha_composite(t,(x,y))
   if it['name'] not in ['Sleeve.R','Sleeve.L','Bag.L','Bag.R','Hair']:check.alpha_composite(t,(x,y))
  z.writestr('stack.xml',ET.tostring(doc,encoding='utf-8',xml_declaration=True));z.writestr('mergedimage.png',dump(out));thumb=out.copy();thumb.thumbnail((256,256));z.writestr('Thumbnails/thumbnail.png',dump(thumb))
 out.save(C/f'{v}_reassembled.png');check.save(C/f'{v}_exposed.png');patch.save(C/f'{v}_patches.png')
 diff=cv2.absdiff(full,np.asarray(out));diff[full[:,:,3]==0,:3]=0
 Image.fromarray(np.uint8(np.minimum(255,diff.max(2).astype('int32')*8))).save(C/f'{v}_diff_x8.png')
 print(v,'layers',len(parts),'mismatch',int((diff.max(2)>0).sum()),'largest',diff.max(),'candidate',sum(i['candidate'] for i in parts))
 assert not diff.any()
 return parts
if __name__=='__main__':
 parts=[]
 for v in 'LBR':parts+=split(v,len(parts))
 (A/'layers.json').write_text(json.dumps(parts,indent=1,ensure_ascii=False))
