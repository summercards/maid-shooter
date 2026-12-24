"""Extract the two original full figures and register to the common review plane."""
from pathlib import Path
from PIL import Image, ImageDraw,ImageFont
import numpy as np,cv2,json
from scipy import ndimage as nd
P=Path(__file__).resolve().parents[1]
S=P/'Source';D=P/'Review';W,H=1672,941
def keep_main(m):
 n,o,s,_=cv2.connectedComponentsWithStats(m.astype('uint8'),8);return o==(1+np.argmax(s[1:,4]))
def closeholes(m,cut):
 n,o,s,_=cv2.connectedComponentsWithStats((~m).astype('uint8'),8);return m|(s[o,4]<cut)
def remap(im,src,dst):
 # Piecewise affine triangles, same transform for art and landmark evidence.
 from scipy.spatial import Delaunay
 src,dst=map(lambda a:np.array(a,'f'),(src,dst))
 tri=Delaunay(dst); X=np.full((H,W,2),-100,'f')
 for ii in tri.simplices:
  q=dst[ii];p=src[ii]; M=cv2.getAffineTransform(q,p)
  x,y,w,h=cv2.boundingRect(q);r=min(W,x+w+1);b=min(H,y+h+1);x=max(x-1,0);y=max(y-1,0)
  if r<=x or b<=y: continue
  hole=np.zeros((b-y,r-x),np.uint8);cv2.fillConvexPoly(hole,np.rint((q-[x,y])*16).astype('int32'),1,shift=4)
  j,i=np.where(hole>0);j+=y;i+=x;X[j,i]=np.stack((i,j),1)@M[:,:2].T+M[:,2]
 a=im.astype('f')/255;a[:,:,:3]*=a[:,:,3:]
 b=cv2.remap(a,X,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
 b[:,:,:3]/=np.maximum(.001,b[:,:,3:]);b[b[:,:,3]<.01]=0
 return np.uint8(np.clip(b*255+.5,0,255))
def proof(out,v):
 a=Image.fromarray(out);cut=a.crop(a.getbbox());cut.thumbnail((540,615));bb=Image.new('RGB',(cut.width*3+28,cut.height+12),(91,94,100))
 for i,c in enumerate(((26,28,39),(137,137,137),(253,250,247))):
  base=Image.new('RGB',cut.size,c);base.paste(cut,mask=cut.getchannel('A'));bb.paste(base,(7+i*(cut.width+7),6))
 bb.save(D/f'Checks/{v}_matte.jpg',quality=96)
def side(v):
 f='01_Left' if v=='L' else '02_Right'
 im=np.array(Image.open(S/(f+'.jpg')).convert('RGB'));a=im.astype('float32');y,x=np.indices(im.shape[:2]);r,g,b=a.transpose(2,0,1)
 if v=='L':
  mask=((r-g>10)|(b-g>12)|(g<215)|(r<217)|(b<219))&(x>=743)&(x<=1531)
  mask[(x>1508)&((y>282)|(y<263))]=0
  mask[(x>1527)&((y>278)|(y<265))]=0
  mask=keep_main(mask);mask=closeholes(mask,1750)
  # Opening between forearm and prop, retained independently of flood fill.
  gap=np.zeros(mask.shape,'uint8');cv2.fillPoly(gap,[np.int32([(1329,319),(1344,299),(1357,298),(1371,302),(1363,305),(1359,316),(1357,331),(1351,345),(1348,347)])],1)
  mask[(gap>0)&(g>207)&(np.abs(r-g)<18)]=False
  mask[(x>1504)&(y>=280)]=False
  mask[(x>1527)]=False
  # Keep only the detail in the opening beside the elbow, not the checker.
  anchors={'Foot.L':[778,919],'Foot.R':[1333,918],'Hips':[1042,314],'Chest':[1227,318],'Head':[1280,186],'Shoulder':[1261,286],'Palm.R':[1393,309],'Palm.L':[1445,298],'Knee.L':[927,573],'Knee.R':[1205,577],'Crown':[1258,109],'Hair.L':[1161,195],'Hair.R':[1384,186]}
  def reg(x,y):
   return (round(680+(x-778)*1.041,2),round(y-32+(x-778)*.016*max(0,(y-420)/500),2))
  knots=[(x,y) for y in [40,420,680,920,960] for x in [710,970,1230,1580]]
 else:
  mask=keep_main(np.max(a,2)>45);mask=closeholes(mask,280)
  anchors={'Foot.L':[340,1309],'Foot.R':[904,1271],'Hips':[711,417],'Chest':[477,395],'Head':[489,213],'Shoulder':[385,322],'Palm.R':[363,446],'Palm.L':[225,385],'Knee.L':[502,803],'Knee.R':[699,802],'Crown':[467,115],'Hair.L':[355,206],'Hair.R':[616,216]}
  def reg(x,y):
   return (round(773+(x-340)*.672,2),round(87+(y-115)*.697-min(1,max(0,(x-398)/445))*max(0,(y-510)/755)*28.5-9*max(0,1-abs(510-y)/350),2))
  knots=[(x,y) for y in [60,160,510,890,1350,1410] for x in [30,398,620,843,1040]]
 # Decontaminate the external 1-px boundary, keeping the interior RGB.
 mask=mask.astype('uint8')
 k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
 body=y>(250 if v=='L' else 305)
 smooth=cv2.morphologyEx(mask,cv2.MORPH_OPEN,k)
 smooth=cv2.morphologyEx(smooth,cv2.MORPH_CLOSE,k)
 mask[body]=smooth[body]
 mask=cv2.GaussianBlur(mask.astype('f'),(5,5),.63)
 # Matte inset along the baked light/dark backing on the two JPEGs.
 dist=cv2.distanceTransform((mask>=.5).astype('uint8'),cv2.DIST_L2,5)
 opacity=np.clip((dist-.55-(.32 if v=='L' else .55))*1.2,0,1)
 opacity[~body]=mask[~body]
 mask=(mask>.5).astype('uint8'); e=cv2.erode(mask,np.ones((3,3),np.uint8));edge=(mask>0)&(e==0)
 _,ij=nd.distance_transform_edt(e==0,return_indices=True)
 rgb=im.copy();rgb[edge]=np.rint(.36*a[edge]+.64*a[ij[0][edge],ij[1][edge]]).astype('uint8')
 opacity=cv2.GaussianBlur(opacity,(3,3),.50)
 rgba=np.dstack([rgb,np.rint(opacity*255).astype('uint8')]);rgba[rgba[:,:,3]==0]=0
 Image.fromarray(rgba).save(S/(v+'_original.png'));Image.fromarray(rgba[:,:,3]).save(S/(v+'_mask.png'))
 src=knots+list(anchors.values());dst=[reg(*a) for a in src]
 out=remap(rgba,src,dst);Image.fromarray(out).save(S/(v+'.png'));proof(out,v)
 return dict(points={k:reg(*a) for k,a in anchors.items()},source=anchors,warp=[src,dst])
if __name__=='__main__':
 z={v:side(v) for v in 'LR'};(S/'side_points.json').write_text(json.dumps(z,ensure_ascii=False,indent=1))
