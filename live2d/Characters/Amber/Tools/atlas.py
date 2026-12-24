from source import *
import rectpack as rp, csv,sys,subprocess
A=P/'Art';T=P/'Textures';C=D/'Checks'
parts=json.loads((A/'layers.json').read_text())
assert not any(t['missing'] or t['full_difference'] for t in json.loads((C/'lap.json').read_text()))
def pack(items):
 for percent in range(100,55,-1):
  for algo in [rp.MaxRectsBssf,rp.MaxRectsBaf,rp.MaxRectsBlsf,rp.MaxRectsBl]:
   for order in [rp.SORT_AREA,rp.SORT_LSIDE,rp.SORT_PERI,rp.SORT_SSIDE]:
    p=rp.newPacker(pack_algo=algo,sort_algo=order,rotation=False);p.add_bin(1024,1024,count=1)
    for it in items:
     sw,sh=it['rect'][2:];s=percent/100 if 'Leg.' in it['name'] else 1.0
     p.add_rect(round(sw*s)+6,round(sh*s)+6,rid=it['key'])
    p.pack()
    if len(p.rect_list())==len(items):
     print('leg percent',percent,'algorithm',algo.__name__)
     return {k:[x+3,y+3,w-6,h-6] for _,x,y,w,h,k in p.rect_list()}
 raise ValueError('packing')
def atlas(page):
 items=[t for t in parts if (t['view']=='R')==(page==2)]
 slots=pack(items);col=np.zeros((1024,1024,4),'uint8');id16=np.zeros((1024,1024,4),'uint16')
 for it in items:
  k=it['key'];x,y,w,h=slots[k];it['slot']=[x,y,w,h];it['page']=page
  img=Image.open(P/it['file'])
  im=np.array(img.resize((w,h),Image.Resampling.LANCZOS) if img.size!=(w,h) else img)
  buf=np.pad(im,((3,3),(3,3),(0,0)),mode='constant')
  # Each transparent edge stores its own nearest colour, including the three-pixel gutter.
  nn=nd.distance_transform_edt(buf[:,:,3]==0,return_distances=False,return_indices=True)
  buf[:,:,:3]=buf[nn[0],nn[1],:3]
  area=np.s_[y-3:y+h+3,x-3:x+w+3]
  col[area]=buf;id16[area][:,:,:3]=np.array(it['color'],dtype='uint16')*256;id16[area][:,:,3]=buf[:,:,3].astype('uint16')*257
 Image.fromarray(col).save(T/f'Amber_{page}_Color.png')
 cv2.imwrite(str(T/f'Amber_{page}_ID.png'),cv2.cvtColor(id16,cv2.COLOR_RGBA2BGRA))
 return Image.fromarray(col)
pages={p:atlas(p) for p in (1,2)}
(A/'slots.json').write_text(json.dumps(parts,indent=1,ensure_ascii=False))
def bone(n,v):
 side=n[-1];x=n.split('.')[0]
 return {'Band':'Hips / Knee.L','Leg':f'Hips / Knee.{side} / Foot.{side}','Shoe':'Foot.'+side,'Sock':f'Knee.{side} / Foot.{side}','Head':'Head','Hair':'Head / Hair','Shorts':'Hips','Bag':'Hips / Bag.'+side,'Sleeve':'Chest / Shoulder.'+side,'Body':'Hips / Chest / Hem','Arm':f'Shoulder.{side} / Elbow.{side} / Grip','Prop':'Grip','Palm':'Grip'}[x]
header=next(csv.reader(open(P/'部件登记表.csv',encoding='utf-8-sig')))
with open(P/'部件登记表.csv','w',encoding='utf-8-sig',newline='') as ff:
 wri=csv.writer(ff);wri.writerow(header)
 for t in parts:
  k=t['key'];v=t['view'];n=t['name'];real={'L':'图1原画','B':'正背推定稿','R':'图2原画'}[v];reason={'L':'左视，侧脸及右肩在前','B':'正背，后脑与背部印花，左腿带扣、膝宽与右鞋朝向有别','R':'右视，左肩在前，右腿屈膝缩短'}[v]
  row=[k,t['page'],*t['slot'],'#%02x%02x%02x'%tuple(t['color']),'低位留空',k,reason,t['file'],f"{real} + Art/Masks/{k}_patch.png",'1672×941',' '.join(map(str,t['rect'])),'0°',f"{v} 前至后 {t['depth']:02}",f"{t['lap']} px 邻接带，实际补画 {t['filled']} px，见 Review/Checks/{v}_lap2.png",'AM_'+k,t['page']-1,bone(n,v),f'Review/Checks/{v}_reassembled.png']
  assert len(header)==len(row);wri.writerow(row)
for p in (1,2):
 cmd=[sys.executable,str(P.parent.parent/'制作文档/角色制作模板/核对图集.py'),'--color',str(T/f'Amber_{p}_Color.png'),'--id',str(T/f'Amber_{p}_ID.png'),'--slots',str(P/'部件登记表.csv'),'--page',str(p),'--padding','3']
 result=subprocess.run(cmd,check=True,capture_output=True,text=True);print(result.stdout);(C/f'Atlas_{p}.json').write_text(result.stdout)
for v in 'LBR':
 out=Image.new('RGBA',(W,H));src=Image.open(S/(v+'.png'))
 for t in reversed(parts):
  if t['view']!=v:continue
  x,y,w,h=t['slot'];x0,y0,w0,h0=t['rect'];img=pages[t['page']].crop((x,y,x+w,y+h)).resize((w0,h0),Image.Resampling.LANCZOS)
  out.alpha_composite(img,(x0,y0))
 out.save(C/f'{v}_atlas.png')
 aa=np.array(src);bb=np.array(out);i=aa[:,:,3]>127;j=bb[:,:,3]>127
 print(v,'IoU',np.sum(i&j)/np.sum(i|j),'opaque delta',np.abs(aa[i,0:3].astype('float32')-bb[i,0:3]).mean())
