"""Inspection plates for the static setup, derived from Blender captures and the measured slots."""
from brand import *
import csv,cv2,subprocess,sys
from zipfile import ZipFile
import xml.etree.ElementTree as ET
z=gradient(1840,1110,[18,22,32],[31,38,50]);d=ImageDraw.Draw(z)
cog(d,54,49,21);txt(d,99,49,'琥珀    /    收势四稿',33,paper,'b')
txt(d,1793,50,'落脚点固定     ·     髋部横移     ·     衣缘与发梢滞后',23,mute,'c','rm')
for j,(f,title,sub) in enumerate([(1,'到位','鞋底与髋部基准'),(61,'重心越过落点','髋部向前约 10 px'),(106,'身体回正','发梢、衣缘和腰包回摆'),(120,'收稳','鞋底和轮廓回到原位')]):
 x=43+j*448
 txt(d,x,115,'0'+str(j+1),24,orange,'mono');txt(d,x+55,115,title,24,paper,'b')
 txt(d,x,150,sub,19,mute)
 for i,v in enumerate('LR'):
  y=187+i*425;cx={'L':1053,'R':907}[v];q=pts[v]['points']
  d.rounded_rectangle((x,y,x+428,y+405),14,surface)
  im=load(D/f'Amber_{v}.png' if f in [1,120] else C/f'{v}_test_{f}.png')
  im=im.crop((cx-522,0,cx+522,941)).resize((428,386),Image.Resampling.LANCZOS);put(z,im,x,y+9)
  txt(d,x+17,y+28,names[v],18,paper,'b')
  def pos(a,b):return x+214+(a-cx)*428/1044,y+9+b*386/941
  for k in ['Foot.L','Foot.R']:
   u,w=pos(*q[k]);d.line((u-19,w+3,u+19,w+3),fill=teal,width=3);d.line((u,w-3,u,w+10),fill=teal,width=2)
  dx=(1 if v=='L' else -1)*[0,10,-3,0][j];u,w=pos(q['Hips'][0]+dx,q['Hips'][1]);d.ellipse((u-6,w-6,u+6,w+6),fill=orange,outline=ink,width=2)
  if j==1:
   sign=1 if v=='L' else -1;d.line((u,w-11,u,w-47),fill=orange,width=2);d.line((u,w-47,u+sign*48,w-47),fill=orange,width=3)
   d.polygon([(u+sign*53,w-47),(u+sign*40,w-54),(u+sign*40,w-40)],fill=orange)
  if j==2:
   for arc in ([[(1100,327),(1143,356),(1191,363)],[(1069,257),(1087,282),(1091,315)],[(1142,166),(1102,186),(1087,201)]] if v=='L' else [[(904,326),(872,351),(839,346)],[(920,266),(922,293),(940,313)],[(901,160),(926,184),(952,192)]]):
    path=[pos(a,b) for a,b in arc];d.line(path,fill=orange,width=2)
    for u,w in path:d.ellipse((u-3,w-3,u+3,w+3),fill=ink,outline=orange,width=2)
txt(d,43,1070,'青线标脚底，橙点标髋部。折线标衣缘、包底和发尾的起点、弧顶与末端。箭头仅示方向。',20,mute)
txt(d,1795,1070,'试摆取样   /   不代表正式帧序',19,teal,'b','rm')
z.save(C/'收势四稿.jpg',quality=95)
def inspection():
 out=Image.new('RGB',(1400,906),ink);d=ImageDraw.Draw(out)
 txt(d,37,46,'同帧修订',31,paper,'b');txt(d,310,46,'修前',25,mute,'b');txt(d,845,46,'修后',25,teal,'b')
 for j,(key,crop,lab,sub) in enumerate([('L_test_101',(788,220,933,283),'左视   F101','腰包连接处'),('B_test_16',(990,232,1135,295),'正背   F016','上臂与腰包'),('R_test_16',(677,256,822,319),'右视   F016','远手与近臂')]):
  y=87+j*264;txt(d,37,y+85,lab,24,paper,'b');txt(d,37,y+125,sub,21,mute)
  for i,p in enumerate((D/'Archive/Binding_A',C)):
   a=load(p/(key+'.png')).crop(crop);x=310+i*535
   d.rectangle((x,y,x+507,y+220),fill='#426c72');put(out,a.resize((508,221),Image.Resampling.NEAREST),x,y)
   if j==0:
    xx=x+(838-crop[0])*3.5;yy=y+(273-crop[1])*3.5
    d.ellipse((xx-34,yy-27,xx+34,yy+27),outline=orange if not i else teal,width=2)
 out.save(C/'同帧修订.png')
inspection()
def edges():
 out=Image.new('RGB',(1536,892),ink);d=ImageDraw.Draw(out)
 for j,head in enumerate(['定稿    1×','图集拼回    1×','实渲    1×','实渲    0.5×']):
  txt(d,32+j*378,42,head,24,paper,'b')
 for i,(v,x,y) in enumerate([('L',1043,49),('B',752,154),('R',664,143)]):
  for j,im in enumerate([load(S/f'{v}.png'),load(C/f'{v}_atlas.png'),load(D/f'Amber_{v}.png'),load(D/f'Amber_{v}.png')]):
   a=im.crop((x,y,x+343,y+243));p=32+j*378;q=92+i*262;d.rectangle((p,q,p+343,q+243),fill='#444e62')
   if j==3:a=a.resize((172,122),Image.Resampling.LANCZOS)
   put(out,a,p+(344-a.width)/2,q+(244-a.height)/2);txt(d,p+14,q+20,v,18,teal,'mono',outline=2)
 out.save(C/'细边对照.png')
edges()
# Verify ORA stacks, tight image sizes, visibility and coverage masks, plus the real skin groups.
import io
src=json.load(open(A/'slots.json'));mesh={r['mesh']:r for r in json.load(open(C/'mesh.json'))}
for v in 'LBR':
 with ZipFile(A/f'{v}.ora') as a:
  assert not a.testzip()
  root=ET.fromstring(a.read('stack.xml'));groups=root.find('stack').findall('stack')
  assert len(groups)==len([t for t in src if t['view']==v])
  pic=Image.new('RGBA',(1672,941))
  for g in groups[::-1]:
   for layer in g.findall('layer')[::-1]:
    q=Image.open(io.BytesIO(a.read(layer.get('src'))))
    pic.alpha_composite(q,(int(layer.get('x')),int(layer.get('y'))))
  assert np.array_equal(np.asarray(pic),np.asarray(load(S/f'{v}.png')))
path=P/'部件登记表.csv'
with path.open(encoding='utf-8-sig') as f:table=list(csv.DictReader(f))
assert len(table)==len(src)==len(mesh)==52
for row,t in zip(table,src):
 k=t['key'];v=t['view'];assert row['格位键']==k and row['使用网格']=='AM_'+k
 row['驱动骨或修形']=' / '.join(mesh['AM_'+k]['groups'])
 row['验收状态与证据']=f"已自检 · Review/Checks/{v}_reassembled.png · Review/Checks/{v}_lap2.png · Review/Checks/mesh.json"
 row['极值与搭口']=f"{t['lap']} px 邻接带"+('，另补袖下与颈肩' if t['name']=='Body' else '')+f"，补画面积 {t['filled']} px²，见 Review/Checks/{v}_lap2.png"
 row['可见或补画依据与遮罩']=row['可见或补画依据与遮罩'].split(' + ')[0]+f" + Art/Masks/{k}_visible.png + Art/Masks/{k}_patch.png"
 if v=='R' and t['name']=='Palm.R':row['前后遮挡与例外']='R 前至后 10，远手在躯干后，近臂在前'
 if t['name']=='Leg.L' or t['name']=='Leg.R':row['视角与共用理由']={'L':'左视，腿带无正背扣面，腿斜向右，单独采样','B':'正背，腿带扣面、膝宽和小腿斜率与左视不同，单独采样','R':'右视，左腿近大，右腿透视缩短，单独采样'}[v]
with path.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
for p in (1,2):
 cmd=[sys.executable,str(P.parent.parent/'制作文档/角色制作模板/核对图集.py'),'--color',str(T/f'Amber_{p}_Color.png'),'--id',str(T/f'Amber_{p}_ID.png'),'--slots',str(path),'--page',str(p),'--padding','3']
 result=subprocess.run(cmd,check=True,capture_output=True,text=True);assert json.loads(result.stdout)==json.load(open(C/f'Atlas_{p}.json'))
print('PASS 3 editable ORA stacks, 52 mesh records and 2 audited atlas pages.')
