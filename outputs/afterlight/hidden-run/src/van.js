import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { vanSurfaces } from './van-surfaces.js'
import { buildVisor } from './van-visor.js'

const V=T.Vector3, H=Math.PI*.5, PI=Math.PI

export function createVan(){
  const scene=new T.Scene()
  let seed=14811
  const rd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
  const maps=vanSurfaces(rd)
  scene.background=new T.Color(0x112135)
  scene.environment=maps.environment
  scene.environmentIntensity=.59
  scene.fog=new T.FogExp2(0x405871,.081)
  // Local geometry helpers. A single static mesh per surface keeps the van inexpensive.
  function group(parent,x=0,y=0,z=0,ry=0,rx=0,rz=0){
    const g=new T.Group();g.position.set(x,y,z);g.rotation.set(rx,ry,rz,'YXZ');parent.add(g);return g
  }
  function mat(color,metalness=.1,roughness=.65,fabric=false,relief=.001){
    const map=fabric?maps.fiber:maps.scratches
    return new T.MeshStandardMaterial({color,map,metalness,roughness,bumpMap:map,bumpScale:relief,roughnessMap:map})
  }
  function lit(col,power=1){return new T.MeshBasicMaterial({color:new T.Color(col).multiplyScalar(power)})}
  function put(g,geom,m,x=0,y=0,z=0,rx=0,ry=0,rz=0){
    const a=new T.Mesh(geom,m);a.position.set(x,y,z);a.rotation.set(rx,ry,rz,'YXZ');g.add(a);return a
  }
  function box(g,m,x,y,z,w,h,d,r=0,rx=0,ry=0,rz=0,segments=1){
    return put(g,r?new RoundedBoxGeometry(w,h,d,segments,r):new T.BoxGeometry(w,h,d),m,x,y,z,rx,ry,rz)
  }
  function cyl(g,m,x,y,z,r,l,rx=0,ry=0,rz=0,n=16,rb=r){
    return put(g,new T.CylinderGeometry(r,rb,l,n),m,x,y,z,rx,ry,rz)
  }
  function ring(g,m,x,y,z,r,d,rx=0,ry=0,rz=0,n=32,k=6){
    return put(g,new T.TorusGeometry(r,d,k,n),m,x,y,z,rx,ry,rz)
  }
  function sphere(g,m,x,y,z,w,h,d,rz=0,rx=0,ry=0,n=16){
    const s=put(g,new T.SphereGeometry(1,n,Math.floor(n*.65)),m,x,y,z,rx,ry,rz);s.scale.set(w,h,d);return s
  }
  function plane(g,m,x,y,z,w,h,rx=0,ry=0,rz=0){return put(g,new T.BoxGeometry(w,h,.00047),m,x,y,z,rx,ry,rz)}
  function tube(g,m,pts,r,n=20,k=7){
    return put(g,new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>new V(...p))),n,r,k),m)
  }
  function batch(root,shadow=true){
    root.updateWorldMatrix(true,true)
    const inv=root.matrixWorld.clone().invert()
    const bins=new Map()
    root.traverse(o=>{
      if(!o.isMesh)return
      const m=o.material
      if(!bins.has(m))bins.set(m,[])
      const geom=o.geometry.index?o.geometry.toNonIndexed():o.geometry
      geom.applyMatrix4(new T.Matrix4().multiplyMatrices(inv,o.matrixWorld))
      bins.get(m).push(geom)
    })
    root.clear()
    for(const [m,pieces] of bins){
      const mesh=put(root,pieces.length===1?pieces[0]:mergeGeometries(pieces),m)
      mesh.receiveShadow=!!m.isMeshStandardMaterial
      mesh.castShadow=shadow&&mesh.receiveShadow
    }
  }
  const M={
    black:mat(0x151619,.16,.78), seal:mat(0x242932,.05,.8,true), void:mat(0x080709,.05,.89),
    iron:mat(0x414b50,.58,.53), dull:mat(0x727674,.58,.48),chrome:mat(0xb9c3c4,.82,.29),
    paint:mat(0x63706f,.37,.64),cream:mat(0xc7ba9f,.24,.68), orange:mat(0xf0671b,.17,.54),
    yellow:mat(0xe1a647,.27,.56),rust:mat(0x833a24,.32,.7),oxide:mat(0x614c3b,.14,.77),
    red:mat(0xba2c17,.1,.64),blue:mat(0x17434d,.4,.52), green:mat(0x444736,.38,.73),
    seat:mat(0x7c5237,.05,.62,true,.005),leather:mat(0x483733,.04,.62,true,.005),
    cloth:mat(0x38434b,.02,.88,true,.006), paper:mat(0xcac4b1,0,.91), cable:mat(0x212427,.03,.52),
    amber:lit(0xff8133,4.7),warm:lit(0xffc579,7.5),cool:lit(0xb1eaff,4),led:lit(0x63ffd8,3),
    hot:lit(0xff4010,3),sky:lit(0x5298d7,2)
  }
  const world=group(scene)
  const decal=(g,s,x,y,z,w,h,...colors)=>plane(g,maps.decal(s,...colors),x,y,z,w,h)
  const {black,seal,void:gap,iron,dull,chrome,paint,cream,orange,yellow,rust,oxide,red,blue,green,seat,leather,cloth,paper,cable,amber,warm,cool,led,hot}=M
  const darkPatch=new T.MeshBasicMaterial({map:maps.paint(128,128,c=>{
    const p=c.createRadialGradient(64,64,0,64,64,64)
    p.addColorStop(0,'#000f');p.addColorStop(.48,'#0009');p.addColorStop(1,'#0000')
    c.fillStyle=p;c.fillRect(0,0,128,128)
  }),transparent:true,opacity:.78,depthWrite:false})
  const ao=(g,x,y,z,w,d)=>plane(g,darkPatch,x,y,z,w,d,-H)
  function bolt(g,x,y,z,r=.007){
    cyl(g,black,x,y,z,r*1.38,r*.32,H,0,0,10)
    cyl(g,chrome,x,y,z+r*.29,r,r*.52,H,0,0,6)
  }
  function handle(g,x,y,z,width=.16){
    for(const sign of [-1,1])box(g,iron,x+sign*width*.5,y,z+.014,.024,.039,.036,.006)
    box(g,chrome,x,y,z+.044,width+.021,.023,.027,.007)
    box(g,black,x,y,z+.044,width*.74,.027,.03,.007)
  }
  function vents(g,x,y,z,n,w=.14){
    for(let i=0;i<n;i++){
      box(g,gap,x,y+i*.013,z,w,.008,.004)
      box(g,dull,x,y+.004+i*.013,z+.004,w,.003,.009)
    }
  }
  function pane(g,x,y,z,w,h){
    box(g,iron,x,y,z-.028,w+.16,h+.155,.088,.042)
    box(g,dull,x,y,z+.01,w+.086,h+.086,.044,.021)
    box(g,seal,x,y,z+.022,w+.075,h+.076,.043,.02)
    box(g,gap,x,y,z+.026,w+.026,h+.027,.043,.016)
    plane(g,maps.windowGlass(w,h),x,y,z+.048,w,h)
    const n=Math.ceil(h/.046)
    for(let i=0;i<n;i++){
      const yy=y+(i-(n-1)*.5)*h/n
      box(g,dull,x,yy,z+.071,w-.007,.003,.035,0,-.43-.06*Math.sin(i*.6))
      box(g,iron,x,yy-.006,z+.087,w-.007,.002,.004)
    }
    for(let s of [-1,1])cyl(g,cable,x+w*.364*s,y,z+.089,.0019,h)
    for(let i=0;i<5;i++)for(const side of [-1,1])bolt(g,x+(i*.25-.5)*w,y+(h*.5+.059)*side,z+.016)
    box(g,iron,x,y-h*.5-.064,z+.064,w+.1,.026,.095,.007)
    box(g,chrome,x,y-h*.5-.05,z+.092,w+.1,.005,.02)
  }
  // The rear pair of doors. Independent steel stampings, rubber gaskets and lock bars.
  const rear=group(world,0,0,-1.64)
  box(rear,paint,0,1.2,-.145,2.46,2.52,.12)
  box(rear,seal,0,1.17,-.052,2.26,2.28,.08,.038)
  for(const s of [-1,1]){
    let x=s*.526
    box(rear,paint,x,1.15,-.028,1.026,2.19,.108,.047)
    box(rear,iron,x,.584,.029,.862,.858,.016,.007)
    box(rear,blue,x,.58,.042,.805,.802,.024,.011)
    for(let j=0;j<6;j++)box(rear,iron,x+.33-j*.133,.58,.068,.073,.72,.052,.024)
    pane(rear,x,1.586,.052,.828,.84)
    box(rear,dull,s*1.06,1.163,.036,.048,2.19,.06,.013)
    for(let j=0;j<4;j++){
      box(rear,iron,x,.193+j*.281,.087,.827,.041,.028,.006)
      for(const dir of [-1,1])bolt(rear,x+dir*.364,.193+j*.281,.101)
    }
    for(let j=0;j<3;j++){
      box(rear,black,s*.972,.26+j*.837,.113,.135,.084,.035,.012)
      cyl(rear,dull,s*.945,.26+j*.837,.131,.025,.124)
    }
    box(rear,black,x,2.115,.046,.85,.084,.063,.018)
    cyl(rear,chrome,x,2.113,.078,.022,.838,0,0,H)
    cyl(rear,seal,x,2.113,.079,.026,.652,0,0,H)
  }
  cyl(rear,dull,.034,1.12,.122,.021,2.152)
  for(let i=0;i<4;i++)box(rear,iron,.034,.25+i*.6,.14,.085,.054,.071,.014)
  box(rear,black,.05,1.022,.139,.143,.165,.076,.015)
  box(rear,chrome,.135,1.017,.184,.217,.033,.042,.01)
  box(rear,orange,.19,1.017,.184,.113,.038,.047,.015)
  decal(rear,'CAUTION   /   AUTO',-.57,1.034,.106,.314,.06,'#17171a','#f4a839')
  // Ceiling, weatherproof housings and flexible looms.
  box(world,iron,0,2.411,.56,2.53,.14,4.72)
  for(let i=0;i<14;i++)box(world,paint,-1.053+i*.162,2.339,.548,.139,.044,4.646,.018)
  for(let j=0;j<6;j++){
    const z=-1.53+j*.819
    box(world,dull,0,2.308,z,2.444,.082,.078,.02)
    box(world,iron,0,2.278,z,2.444,.038,.093,.014)
  }
  for(const s of [-1,1]){
    box(world,iron,s*.238,2.247,.46,.099,.071,4.21,.015)
    for(let i=0;i<20;i++)box(world,gap,s*.238,2.208,-1.482+i*.21,.048,.005,.119)
    for(let j=0;j<2;j++){
      const z=-.722+j*1.814
      box(world,black,s*.349,2.243,z,.147,.088,1.552,.026)
      box(world,dull,s*.349,2.199,z,.107,.043,1.411,.014)
      box(world,s>0?warm:cool,s*.349,2.176,z,.074,.023,1.338,.01)
      for(let i=0;i<9;i++)box(world,iron,s*.349,2.158,z-.639+i*.16,.11,.012,.006)
    }
  }
  for(let k=0;k<7;k++){
    const x=-.669+.055*k
    const p=[]
    for(let i=0;i<7;i++){
      p.push([x,2.218,-1.49+i*.61])
      p.push([x,2.213-.034*rd(),-1.185+i*.61])
    }
    tube(world,k===1?orange:k===4?dull:cable,p,.015+rd()*.009,50)
  }
  for(let j=0;j<6;j++)box(world,iron,-.522,2.196,-1.49+j*.61,.382,.027,.056,.006)
  box(world,black,0,.007,.58,2.32,.092,4.666)
  for(let i=0;i<19;i++)box(world,seal,-1.076+i*.119,.053,.58,.104,.015,4.632,.005)
  // A structural shell surrounds both side bays.
  const left=group(world,-1.15,0,.58,H)
  const right=group(world,1.15,0,.58,-H)
  for(const wall of [left,right]){
    box(wall,paint,0,1.19,-.092,4.598,2.46,.15,.046)
    for(let i=0;i<6;i++){
      const x=-2.2+i*.882
      box(wall,iron,x,1.21,.006,.132,2.42,.056,.02)
      for(let j=0;j<9;j++)bolt(wall,x, .26+.237*j,.036)
    }
    for(let j=0;j<3;j++)box(wall,iron,0,.26+.32*j,.053,4.48,.042,.081,.011)
    box(wall,iron,0,2.213,.126,4.55,.221,.448,.048)
    box(wall,dull,0,2.159,.347,4.523,.079,.074,.023)
    for(let j=0;j<7;j++){
      const x=-1.883+.627*j
      box(wall,black,x,2.16,.389,.606,.193,.038,.014)
      box(wall,j===5?rust:paint,x,2.169,.41,.59,.173,.027,.012)
      box(wall,seal,x,2.131,.434,.144,.048,.033,.009)
      box(wall,chrome,x,2.13,.455,.123,.016,.025,.006)
      for(const s of [-1,1])bolt(wall,x+.244*s,2.196,.425)
    }
    tube(wall,iron,[[-2.08,2.05,.318],[-1.93,2.012,.433],[1.95,2.012,.433],[2.087,2.05,.318]],.016,22)
    for(let i=0;i<6;i++)box(wall,black,-1.92+i*.739,2.032,.414,.049,.097,.068,.016)
  }
  pane(left,1.478,1.496,.054,1.065,.87)
  pane(left,.061,1.498,.054,1.454,.868)
  pane(left,-1.432,1.497,.054,1.17,.87)
  for(const x of [-2.1,-.756,.865,2.093]){
    box(left,iron,x,1.505,.184,.066,.996,.145,.028)
    for(let j=0;j<4;j++)bolt(left,x,1.123+.254*j,.258)
  }
  // Venetian shades, rolled up irregularly, and the passenger bench.
  for(let j=0;j<3;j++){
    const x=[1.478,.061,-1.432][j],len=[1.1,1.49,1.2][j],n=[5,8,4][j]
    for(let i=0;i<n;i++)box(left,i===n-1?iron:seal,x,1.921-i*.031,.155,len,.011,.069,.004,.358,0,i*.002)
    for(const s of [-1,1])cyl(left,cable,x+s*len*.36,1.925-n*.015,.19,.003,n*.032)
  }
  box(left,blue,.24,.287,.295,3.33,.495,.608,.04)
  for(let j=0;j<4;j++){
    const x=-.963+.784*j
    box(left,iron,x,.29,.592,.759,.406,.071,.022)
    box(left,paint,x,.315,.623,.736,.329,.037,.016)
    handle(left,x,.39,.64)
    vents(left,x,.186,.642,4,.388)
    box(left,leather,x,.544,.393,.762,.138,.633,.06,0,0,0,2)
    box(left,leather,x,.793,.173,.755,.501,.169,.067,-.137,0,0,2)
    for(let i=0;i<7;i++){
      box(left,seat,x-.312+i*.104,.814,.253,.102,.425,.071,.028,-.137)
      box(left,seat,x-.312+i*.104,.598,.468,.102,.055,.462,.02)
      for(const s of [-1,1]) {
        const u=x-.312+i*.104+s*.035
        tube(left,leather,[[u,.651,.306],[u,.817,.284],[u,.969,.263],[u,1.003,.253]],.0019,6,4)
      }
    }
    box(left,seal,x+.361,.848,.318,.056,.498,.017,.008,-.15)
    box(left,black,x+.361,1.056,.285,.081,.064,.024,.007,-.15)
    box(left,dull,x+.361,1.076,.298,.062,.023,.021,.007,-.15)
    bolt(left,x+.361,1.077,.309)
    box(left,iron,x+.361,.875,.332,.066,.081,.018,.006,-.15)
    box(left,seal,x+.361,.881,.344,.054,.025,.014,.004,-.15)
    box(left,red,x+.351,.679,.598,.046,.079,.036,.011,.23)
  }

  function caseBox(g,x,y,z,w,h,d,m,angle=0){
    const a=group(g,x,y,z,angle)
    ao(a,0,.003,0,w*1.5,d*1.6)
    box(a,black,0,h*.5,0,w,h,d,.029)
    box(a,m,0,h*.36,0,w+.013,h*.69,d+.012,.018)
    box(a,m,0,h*.863,0,w+.012,h*.227,d+.012,.018)
    for(const s of [-1,1]){
      box(a,iron,s*w*.387,h*.505,0,.042,h+.011,d+.026,.014)
      box(a,black,s*w*.31,h*.714,d*.5+.013,.063,h*.38,.025,.01)
      box(a,dull,s*w*.31,h*.687,d*.5+.028,.038,h*.26,.016,.006)
      bolt(a,s*w*.31,h*.86,d*.5+.028)
    }
    for(let i=-3;i<=3;i++)box(a,m,i*w*.079,h*.262,d*.5+.008,.022,h*.383,.017,.008)
    handle(a,0,h*.672,d*.5+.012,w*.293)
    box(a,black,0,h+.002,0,w*.413,.009,.064,.004)
    box(a,dull,0,h+.011,0,w*.369,.015,.025,.006)
    return a
  }
  caseBox(left,1.412,.64,.443,.562,.28,.354,green,-.068)
  const pack=caseBox(left,1.442,.936,.39,.483,.225,.31,rust,.045)
  decal(pack,'XR - 07',-.016,.081,.168,.245,.064,'#151713','#df852a',4)
  caseBox(left,.765,.643,.432,.578,.25,.328,blue,-.16)
  caseBox(left,-1.891,.071,.401,.476,.492,.645,oxide)
  caseBox(left,-1.886,.593,.41,.475,.349,.611,green)
  caseBox(rear,-.295,.063,.49,.625,.321,.492,green,-.23)
  caseBox(rear,.392,.059,.354,.53,.461,.491,rust,.045)
  // The short-wave station to port. Dedicated textured, emissive instruments.
  const rig=group(left,.388,.621,.449,-.671)
  box(rig,black,0,.226,0,.556,.442,.321,.028)
  box(rig,green,0,.212,.021,.542,.386,.338,.014)
  for(const s of [-1,1])box(rig,iron,s*.263,.226,.037,.038,.459,.341,.009)
  for(let i=0;i<2;i++){
    const y=.132+i*.172
    box(rig,black,0,y,.194,.456,.141,.028,.009)
    for(let j=0;j<4;j++){
      cyl(rig,dull,-.004+j*.063,y+.012,.222,.026,.044,H)
      cyl(rig,seal,-.004+j*.063,y+.012,.24,.023,.033,H)
      box(rig,j===3?orange:cream,-.004+j*.063,y+.027,.258,.004,.014,.002)
      box(rig,j%2===0?amber:led,-.004+j*.063,y-.039,.209,.019,.005,.003)
    }
    box(rig,iron,-.132,y,.214,.165,.096,.015)
    box(rig,i?amber:M.sky,-.132,y,.224,.14,.061,.004)
    for(let j=0;j<11;j++)box(rig,seal,-.198+j*.013,y+.021,.226,.003,.013,.002)
    box(rig,black,-.15,y,.227,.005,.053,.003,0,0,0,-.233)
  }
  cyl(rig,iron,0,.52,0,.048,.26)
  function display(g,x,y,z,ry,amberScreen=false,size=1){
    const a=group(g,x,y,z,ry,-.08);a.scale.setScalar(size)
    box(a,iron,0,0,0,.622,.397,.113,.027)
    box(a,gap,0,0,.055,.611,.385,.053,.024)
    box(a,seal,0,.003,.079,.58,.344,.019,.009)
    plane(a,maps.monitor(amberScreen),0,.003,.09,.549,.319)
    for(const s of [-1,1]){
      for(const q of [-1,1])bolt(a,s*.279,q*.165,.085,.005)
      box(a,iron,s*.308,.006,-.004,.02,.261,.124,.008)
    }
    for(let i=0;i<6;i++)box(a,i<5?dull:led,.099+i*.028,-.179,.084,.018,.006,.004)
    box(a,orange,-.228,-.178,.084,.081,.004,.003)
  }
  display(rig,0,.664,0,0,false,.955)
  tube(rig,cable,[[.189,.549,.013],[.274,.467,-.015],[.318,.179,-.025],[.331,.043,.143],[.234,.046,.198]],.014)
  tube(rig,orange,[[-.206,.561,.019],[-.306,.38,.095],[-.367,.118,.08],[-.308,.177,.19],[-.252,.168,.146]],.008)
  // The starboard worktop, steel tool drawers and perforated utility boards.
  box(right,iron,-.059,.486,.312,4.128,.883,.616,.029)
  for(let j=0;j<6;j++){
    const x=-1.756+.683*j
    box(right,gap,x,.528,.609,.675,.817,.053,.018)
    for(let i=0;i<4;i++){
      const y=.236+i*.191
      box(right,j%3===1?rust:paint,x,y,.641,.645,.178,.039,.009)
      box(right,iron,x,y+.027,.668,.543,.051,.017,.007)
      box(right,chrome,x,y+.042,.683,.51,.019,.041,.005)
      box(right,cream,x+.204,y-.035,.662,.094,.029,.005)
      bolt(right,x-.287,y,.662)
    }
  }
  box(right,leather,-.055,.945,.322,4.189,.099,.788,.021)
  box(right,oxide,-.055,.992,.339,4.203,.031,.77,.011)
  box(right,chrome,-.055,.959,.726,4.199,.045,.025,.006)
  for(let j=0;j<25;j++)bolt(right,-2.032+j*.164,.955,.739)
  const perfs=maps.paint(128,128,(c,w,h)=>{
    c.fillStyle='#565044';c.fillRect(0,0,w,h)
    for(let y=8;y<h;y+=16)for(let x=8;x<w;x+=16){
      c.fillStyle='#8b867d';c.beginPath();c.arc(x,y+1,2.5,0,6.29);c.fill()
      c.fillStyle='#121215';c.beginPath();c.arc(x,y,2.5,0,6.29);c.fill()
    }
  })
  perfs.repeat.set(3.8,3.5)
  const peg=new T.MeshStandardMaterial({map:perfs,bumpMap:perfs,bumpScale:.004,metalness:.29,roughness:.649})
  for(let j=0;j<4;j++){
    const x=-1.6+j*1.071
    box(right,seal,x,1.509,.088,1.067,.986,.078,.021)
    plane(right,peg,x,1.509,.129,1.028,.92)
    box(right,iron,x,1.966,.24,1.041,.059,.346,.021)
    box(right,j===3?cool:warm,x,1.933,.319,.922,.018,.061,.008)
    for(const s of [-1,1])for(const u of [-1,1])bolt(right,x+.482*s,1.505+.414*u,.129)
  }
  for(let j=0;j<9;j++){
    const x=-2+j*.091
    cyl(right,chrome,x,1.578,.193,.014,.267)
    cyl(right,j%4===1?orange:seal,x,1.366,.193,.036,.191,0,0,0,14,.019)
    cyl(right,iron,x,1.271,.193,.022,.024)
    ring(right,dull,x,1.741,.193,.036,.009)
  }
  box(right,iron,-1.634,1.479,.213,.835,.071,.11,.013)
  box(right,seal,-1.634,1.491,.268,.808,.024,.012,.004)
  // Maps pinned to the wall, scribbled job slips and the desk notebook.
  const plan=new T.MeshStandardMaterial({map:maps.paint(512,640,c=>{
    c.fillStyle='#d3c6a9';c.fillRect(0,0,512,640)
    c.fillStyle='#524e42';c.font='bold 39px monospace';c.fillText('FIELD SERVICE',29,65)
    c.fillRect(28,90,458,4)
    for(let j=0;j<21;j++){
      c.fillRect(30,118+23*j,4+rd()*323,rd()*4+2)
      c.fillRect(375,118+23*j,13+rd()*96,4)
    }
    c.strokeStyle='#a64a2e';c.lineWidth=4
    c.beginPath();c.ellipse(309,379,93,37,-.19,0,6.29);c.stroke()
  }),roughness:.93})
  const note=new T.MeshStandardMaterial({map:maps.paint(512,480,c=>{
    c.fillStyle='#e7cf6d';c.fillRect(0,0,512,480)
    c.fillStyle='#d0b856';c.fillRect(0,0,512,56)
    c.fillStyle='#282828';c.translate(30,126);c.rotate(-.106)
    c.font='italic bold 57px monospace';c.fillText('LIFT  07',0,29)
    c.fillStyle='#863423';c.font='italic 47px monospace';c.fillText('18:40    ↗',27,115)
    c.fillStyle='#352c26';c.fillRect(45,157,341,6)
    c.font='italic 40px monospace';c.fillText('WEST BAY',113,221)
  }),roughness:.82})
  const transit=new T.MeshStandardMaterial({map:maps.paint(404,464,c=>{
    c.fillStyle='#ddd8c1';c.fillRect(0,0,404,464)
    const g=c.createLinearGradient(0,29,0,375)
    g.addColorStop(0,'#427d89');g.addColorStop(.52,'#facd7d');g.addColorStop(.69,'#62465b');g.addColorStop(1,'#17232d')
    c.fillStyle=g;c.fillRect(19,17,365,361)
    c.fillStyle='#ffda76';c.beginPath();c.arc(257,181,65,0,6.28);c.fill()
    for(let i=0;i<90;i++){
      const x=19+rd()*343,y=124+rd()*187
      c.fillStyle=rd()<.58?'#334d59':'#2b363f';c.fillRect(x,y,19,378-y);c.fillRect(x+5,y-19,3,32)
      for(let j=0;j<4;j++){c.fillStyle='#ff9a37';c.fillRect(x+4,y+13*j+4,6,4)}
    }
    c.fillStyle='#313333';c.font='italic 24px monospace';c.fillText('West Bay  /  06.17',32,427)
  }),roughness:.6})
  for(let i=0;i<5;i++){
    const x=.069+i*.162,y=[1.675,1.615,1.631,1.677,1.495][i]
    const n=group(right,x,y,.137+i*.006,0,-.033,(rd()-.5)*.424)
    const [w,h]=i===1||i===4?[.15,.141]:[.21,.247]
    plane(n,darkPatch,.024,-.027,-.001,w*1.54,h*1.49)
    plane(n,[plan,note,transit,plan,note][i],0,0,0,w,h)
    cyl(n,i%2?yellow:red,0,h*.435,.004,.012,.026,H)
  }
  for(let i=0;i<9;i++)plane(right,i%3?paper:plan,-.716+i*.094,1.009+i*.001,.5,.221,.274,-H,0,(rd()-.5)*1.15)
  box(right,iron,-.739,1.018,.516,.57,.015,.196,.006)
  const keys=['ESC 1 2 3 4 5 6 7 8 9 0 - + DEL PG↑ ↑','TAB Q W E R T Y U I O P [ ] / PG↓ ↓','CAP A S D F G H J K L : " ENT ← → FN','SHIFT Z X C V B N M , . ? ALT + - UP END','CTRL ALT WIN ◇ − − − − − ◇ ALT FN DEL ← ↓ →'];
  const silk=maps.paint(1536,480,(c,w,h)=>{
    c.fillStyle='#22262b';c.fillRect(0,0,w,h);c.textAlign='center';c.textBaseline='middle'
    keys.forEach((row,j)=>row.split(' ').forEach((v,i)=>{
      c.font=(v.length>1?'600 21px':'bold 36px')+' monospace'
      c.fillStyle=j===0&&i===0?'#ff9859':'#d9e3eb';c.fillText(v,i*96+48,j*96+49)
    }))
  })
  const keyTop=new T.MeshStandardMaterial({map:silk,roughness:.46,metalness:.12})
  for(let j=0;j<5;j++)for(let i=0;i<16;i++){
    const x=-.985+i*.033,z=.45+j*.032,y=1.036+.0012*(4-j)
    if(j===4&&i>3&&i<10)continue
    box(right,(i===0&&j===0)?orange:seal,x,y,z,.03,.022,.028,.004)
    const top=box(right,keyTop,x,y+.0101,z,.023,.003,.022,.0013)
    const uv=top.geometry.attributes.uv
    for(let k=0;k<uv.count;k++)uv.setXY(k,(i+uv.getX(k))/16,1-(j+uv.getY(k))/5)
  }
  box(right,black,-.771,1.036,.578,.193,.022,.029,.004)
  for(let k=0;k<3;k++)box(right,k===1?led:seal,-.615+.017*k,1.03,.43,.011,.003,.003)
  // Portable bench meter with selector, shrouded terminals and connected leads.
  const meter=group(right,-.247,1.042,.361,.159,.29)
  ao(right,-.248,1.02,.36,.24,.35)
  box(meter,orange,0,.033,0,.135,.059,.232,.018)
  box(meter,black,0,.059,0,.118,.024,.209,.009)
  box(meter,dull,0,.074,-.055,.103,.009,.064,.004)
  const lcd=maps.decal(' 12.68 V','#202d32','#96b69e',2.1)
  box(meter,lcd,0,.08,-.055,.092,.042,.002,0,-H)
  cyl(meter,iron,0,.078,.031,.037,.014,0,0,0,32)
  cyl(meter,black,0,.09,.031,.023,.023,0,0,0,32)
  box(meter,orange,0,.105,.031,.013,.011,.044,.003,0,.69)
  for(let i=0;i<16;i++){
    const a=i*.339-2.39
    box(meter,i%4===0?orange:cream,.031*Math.sin(a),.086,.031-.031*Math.cos(a),.0016,.0015,.006,0,0,-a)
  }
  for(const s of [-1,1]){
    const m=s===1?red:seal
    cyl(meter,m,s*.039,.084,.083,.011,.03,0,0,0,16)
    tube(meter,m,[[s*.039,.099,.083],[s*.061,.132,.116],[s*.106,.084,.119],[s*.112,.045,.086],[s*.11,.053,.022]],.003,22,6)
  }
  cyl(right,iron,-.735,1.361,.29,.037,.697)
  display(right,-.778,1.479,.377,.482,true,1.16)
  // Power distribution strip, quick-connect plugs and cable ties.
  box(right,black,-.204,1.302,.16,.316,.126,.079,.012)
  box(right,iron,-.204,1.302,.204,.303,.114,.021,.006)
  for(let i=0;i<5;i++){
    const x=-.31+i*.053
    cyl(right,black,x,1.291,.221,.024,.032,H)
    cyl(right,dull,x,1.291,.233,.021,.027,H,0,0,8)
    cyl(right,i===1?rust:cable,x,1.291,.251,.015,.034,H)
    box(right,i===1?amber:led,x,1.335,.217,.009,.006,.005)
  }
  decal(right,'DC   /   AUX',-.216,1.391,.139,.224,.041,'#291d13','#e7aa4d')
  for(let i=0;i<5;i++){
    const x=-.874+i*.053
    tube(right,i===1?rust:cable,[[x,1.486,.29],[x+.083,1.139,.312],[x+.224,1.027,.293+i*.012],[x+.48,1.037,.246+i*.022],[x+.546,1.109,.278+i*.015],[x+.564,1.239,.294],[x+.564,1.291,.262]],.0105,32)
  }
  box(right,iron,-.593,1.111,.322,.265,.024,.035,.009,0,0,-.157)
  const products=['CLEAN','SEAL','FLUX','OIL','SPRAY']
  for(let j=0;j<5;j++){
    const x=.538+.151*j,y=1.009,h=.165+rd()*.113,z=.264+rd()*.122
    ao(right,x,y+.002,z,.265,.282)
    cyl(right,[dull,green,orange,blue,cream][j],x,y+h*.5,z,.058,h)
    cyl(right,chrome,x,y+h,z,.059,.016)
    cyl(right,seal,x,y+h+.037,z,.052,.061,0,0,0,36)
    for(let i=0;i<34;i++){
      const a=i*.1848
      cyl(right,black,x+.052*Math.cos(a),y+h+.037,z+.052*Math.sin(a),.002,.048,0,0,0,5)
    }
    cyl(right,chrome,x,y+.007,z,.059,.012)
    cyl(right,cream,x,y+h*.648,z,.059,.058,0,0,0,36)
    const print=group(right,x,y,z,(rd()-.5)*1.07)
    const label=maps.decal(products[j],'#f1ecdc','#1a2225',3.2)
    put(print,new T.CylinderGeometry(.0599,.0599,.03,22,1,true,-.93,1.86),label,0,h*.647,0)
    cyl(right,black,x,y+h*.387,z,.059,.008)
    for(let i=0;i<4;i++)box(print,cream,0,h*.276-i*.008,.059,.044-.003*i,.002,.001)
  }
  const marker=group(right,.386,1.022,.591,.573)
  ao(marker,0,-.012,0,.104,.282)
  cyl(marker,orange,0,0,0,.011,.19,H)
  cyl(marker,black,0,0,.067,.013,.061,H)
  cyl(marker,chrome,0,0,-.094,.011,.017,H)
  box(marker,chrome,0,.012,.063,.008,.003,.066,.001)
  const tape=group(right,.587,1.01,.568,.357)
  ao(tape,0,.001,0,.224,.181)
  const spool=new T.Shape()
  spool.absarc(0,0,.073,0,PI*2,false)
  const hole=new T.Path()
  hole.absarc(0,0,.041,0,PI*2,true)
  spool.holes.push(hole)
  put(tape,new T.ExtrudeGeometry(spool,{depth:.04,curveSegments:32,bevelEnabled:false}),black,0,.001,0,-H)
  const spoolInner=new T.MeshStandardMaterial({color:0x976b46,side:T.DoubleSide,roughness:.84})
  put(tape,new T.CylinderGeometry(.041,.041,.04,48,1,true),spoolInner,0,.021,0)
  put(tape,new T.RingGeometry(.041,.046,48),cream,0,.0415,0,-H)
  for(let i=0;i<4;i++)ring(tape,seal,0,.041,0,.051+i*.005,.0005,H,0,0,48)
  box(tape,black,.039,.024,.071,.075,.045,.004,0,0,-.052)
  // A pen, a test lead and the identification plate in front of the keyboard.
  const pen=group(right,-.134,1.032,.545,-.718)
  ao(pen,0,-.012,0,.062,.237)
  cyl(pen,blue,0,0,0,.008,.164,H)
  cyl(pen,dull,0,0,-.079,.009,.029,H)
  cyl(pen,chrome,0,0,.086,.003,.009,H)
  box(pen,chrome,0,.008,-.056,.004,.004,.064,.001)
  decal(right,'FIELD     /     07',-.319,.958,.741,.351,.036,'#f4bc57','#191e20',8)
  tube(right,rust,[[.052,1.024,.287],[-.02,1.025,.319],[-.065,1.029,.619],[-.082,1.015,.723],[-.073,.882,.757],[.072,.782,.773],[.124,.844,.758],[.097,.976,.743],[.102,1.018,.68]],.0045,27)
  // Enamelware with a rolled metal lip. Glaze, scratches and the print follow the curved body.
  const mug=group(right,.162,1.009,.601,.521)
  mug.scale.setScalar(.877)
  const glaze=maps.paint(1024,384,(c,w,h)=>{
    const fade=c.createLinearGradient(0,0,0,h)
    fade.addColorStop(0,'#ab947b');fade.addColorStop(.21,'#fff0d5')
    fade.addColorStop(.61,'#ffefd6');fade.addColorStop(.87,'#eee4d4');fade.addColorStop(1,'#534336')
    c.fillStyle=fade;c.fillRect(0,0,w,h)
    for(let k=0;k<2;k++){
      const x=k*512
      c.fillStyle='#242932';c.fillRect(x+173,146,165,116)
      c.fillStyle='#ff6a21';c.fillRect(x+176,149,159,110)
      c.fillStyle='#292626';c.font='900 105px monospace';c.fillText('07',x+193,239)
      c.font='bold 18px monospace';c.fillText(' A F T E R / L',x+170,138)
      c.font='bold 16px monospace';c.fillText('TRANSIT  SYSTEMS',x+178,285)
    }
    c.fillStyle='#253344';c.fillRect(0,92,w,9);c.fillRect(0,312,w,5);c.fillRect(0,324,w,9)
    for(let i=0;i<9000;i++){
      const x=rd()*w,y=rd()*h
      c.fillStyle=rd()>.71?'#fff5e455':'#13100a42';c.fillRect(x,y,1+rd()*3,1+rd())
      if(i%17===0){
        c.fillStyle='#5c462e38';c.fillRect(x,y%82,rd()*4,rd()*53)
      }
    }
  })
  const enamel=new T.MeshStandardMaterial({map:glaze,bumpMap:maps.scratches,bumpScale:.0003,roughness:.242,metalness:.148})
  const profile=[[.0,0],[.062,0],[.065,.001],[.069,.003],[.073,.008],[.076,.015],[.077,.025],[.077,.043],[.077,.061],[.077,.078],[.077,.095],[.077,.112],[.077,.128],[.077,.14],[.078,.145],[.077,.147],[.075,.147],[.074,.144],[.073,.131],[.073,.112],[.067,.014],[0,.007]]
  const cup=new T.LatheGeometry(profile.map(a=>new T.Vector2(...a)),64)
  for(let i=0;i<cup.attributes.position.count;i++){
    const h=cup.attributes.position.getY(i)
    cup.attributes.uv.setY(i,i%profile.length<16?h/.151:1.-(.146-h)*2.)
  }
  put(mug,cup,enamel,0,0,0,0,-H)
  ao(mug,0,.002,0,.312,.279);ao(mug,.03,.002,0,.328,.31)
  ring(mug,iron,0,.146,0,.077,.004,H,0,0,64)
  const mount=mat(0xffecd2,.2,.28,false,.0003)
  tube(mug,mount,[[.077,.118,0],[.111,.118,0],[.134,.096,0],[.129,.055,0],[.103,.032,0],[.076,.035,0]],.011,40,16)
  for(const y of [.036,.118])sphere(mug,mount,.079,y,0,.012,.017,.014)
  const crema=maps.paint(256,256,(c,w,h)=>{
    const p=c.createRadialGradient(128,128,0,128,128,128)
    p.addColorStop(0,'#25150c');p.addColorStop(.71,'#311a11');p.addColorStop(.97,'#553024');p.addColorStop(.99,'#976f43');p.addColorStop(1,'#261709')
    c.fillStyle=p;c.fillRect(0,0,w,h)
    for(let i=0;i<1280;i++){
      const r=119+rd()*8-Math.pow(rd(),5)*8,a=rd()*6.283
      c.fillStyle=rd()<.74?'#ba8a53a3':'#efc6827d'
      c.beginPath();c.arc(128+r*Math.cos(a),128+r*Math.sin(a),rd()*1.95,0,6.283);c.fill()
    }
    c.fillStyle='#ffdeb055'
    c.beginPath();c.ellipse(122,28,41,6,.08,0,6.29);c.fill()
  })
  const coffee=new T.MeshStandardMaterial({map:crema,metalness:.32,roughness:.102,bumpMap:maps.fiber,bumpScale:.00004})
  cyl(mug,coffee,0,.124,0,.0735,.006,0,0,0,64)
  for(let i=0;i<8;i++){
    const g=group(right,-1.91+i*.084,1.016+rd()*.021,.452+rd()*.18,rd()*.5)
    box(g,i%2?chrome:oxide,0,.024,0,.047,.038,.167,.015)
    cyl(g,chrome,0,.029,.114,.013,.123,0,H,H)
  }
  caseBox(right,1.754,1.014,.411,.612,.34,.4,dull,.02)
  for(let j=0;j<3;j++){
    const z=.169+.027*j
    ring(right,j===1?rust:cable,1.349,1.62,z,.191,.015)
    ring(right,cable,1.343,1.62,z,.222,.014)
  }
  tube(right,orange,[[1.338,1.813,.212],[1.092,1.415,.244],[1.287,1.059,.317],[1.285,1.026,.68],[1.424,.867,.781],[1.369,.197,.742]],.012)
  // Suspended task lamp with punched ribs.
  const lamp=group(right,.012,1.013,.306,.737)
  cyl(lamp,iron,0,.034,0,.101,.061)
  tube(lamp,black,[[0,.041,0],[0,.418,0],[-.152,.674,.108],[0,.765,.232],[.029,.742,.239]],.019)
  const hood=group(lamp,.045,.687,.25,0,.41,.382)
  cyl(hood,iron,0,.07,0,.047,.099)
  cyl(hood,yellow,0,0,0,.05,.113,0,0,0,32,.147)
  ring(hood,chrome,0,-.055,0,.144,.006,H)
  cyl(hood,warm,0,-.058,0,.134,.005,0,0,0,32)
  sphere(hood,warm,0,-.064,0,.052,.034,.052)
  // Forward cabin and overhead loose wiring.
  const front=group(world,0,0,2.802,PI)
  box(front,paint,0,1.175,-.026,2.336,2.321,.13)
  pane(front,0,1.565,.061,1.782,.776)
  for(const s of [-1,1]){
    box(front,iron,s*.56,.39,.285,.673,.65,.513,.053)
    box(front,cloth,s*.56,.984,.303,.714,.838,.278,.121,-.164,0,0,2)
    box(front,seal,s*.56,1.517,.286,.513,.261,.234,.084,-.194,0,0,2)
    for(const j of [-1,1])cyl(front,chrome,s*.56+j*.115,1.394,.279,.018,.193)
    handle(front,s*.56,1.141,.427,.398)
  }
  for(let i=0;i<6;i++){
    const z=-1.168+.064*i
    tube(world,i===2?rust:cable,[[-.827,1.924,z],[-.627,1.887-i*.035,z+.093],[-.311,2.154,z+.134],[.17,2.174,z+.073],[.55,2.15,z+.024],[.83,1.937,z]],i===3?.017:.009,32)
  }
  for(let i=0;i<3;i++)tube(world,i===0?orange:cable,[[.874,2.009,-.21+i*.051],[.746,1.863,-.669+i*.06],[.57,1.886-i*.083,-1.137],[.583,2.117,-1.487]],.011)
  // A few mesh safety loops.
  for(let i=0;i<3;i++){
    const z=.18+i*.797
    box(world,leather,-.737,1.916,z,.043,.211,.06,.009)
    ring(world,iron,-.737,1.762,z,.081,.014,0,.81)
  }
  // Static contact shadows under workstations and in the aisle.
  ao(world,-.55,.062,.581,1.251,4.45)
  ao(world,.489,.063,.58,1.117,4.45)
  // Seated legs keep the lower view grounded on tall displays.
  const denim=mat(0x292f34,.01,.94,true,.0014)
  const seam=mat(0x665a49,.05,.842,true,.0005)
  for(const s of [-1,1]){
    const leg=group(world,.135*s,0,1.511,-.148*s)
    sphere(leg,denim,0,.701,-.164,.113,.114,.284,0,-.076,0,24)
    sphere(leg,denim,0,.684,-.399,.112,.118,.119,0,0,0,22)
    cyl(leg,denim,0,.44,-.391,.103,.491,.091,0,0,22,.079)
    for(let i=0;i<3;i++){
      sphere(leg,denim,0,.699,-.247-i*.033,.114,.112,.041,0,-.143*s)
      ring(leg,denim,0,.612-i*.029,-.407,.098,.011,H+.061*i)
    }
    tube(leg,seam,[[s*.073,.782,-.141],[s*.073,.802,-.351],[s*.071,.771,-.444],[s*.069,.701,-.491]],.0025)
    box(leg,seal,0,.129,-.439,.157,.157,.337,.046)
    box(leg,black,0,.083,-.439,.162,.041,.339,.019)
    cyl(leg,leather,0,.222,-.371,.088,.181)
    for(let i=0;i<5;i++)box(leg,cable,0,.212,-.465-i*.019,.112,.014,.009,.003)
    ao(leg,0,.062,-.438,.311,.47)
  }
  batch(world)
  const tools={group,mat,lit,put,box,cyl,ring,sphere,plane,tube,batch,decal,bolt,rd,maps,M}
  const visor=buildVisor(scene,tools)
  scene.add(new T.HemisphereLight(0xc6e7fc,0xffc397,.33))
  function point(x,y,z,col,power,dist){
    const a=new T.PointLight(col,power,dist,1.82)
    a.position.set(x,y,z);scene.add(a);return a
  }
  point(-.78,1.581,.222,0x78c9ff,1.33,2.45)
  point(-.635,1.48,1.591,0x99dbff,1.038,2.02)
  const sweep=point(-.98,1.354,1.59,0xff8943,.04,1.968)
  point(-.37,1.635,-1.222,0x80baff,1.95,2.819)
  point(.639,1.55,-1.076,0xff9c42,.79,1.663)
  point(.59,1.511,.71,0xff9c47,1.432,1.75)
  point(.326,2.026,1.555,0xffb775,.888,1.632)
  const key=new T.SpotLight(0xffc795,6.42,4,1.072,.74,1.7)
  key.position.set(.362,2.119,-.258);key.target.position.set(-.22,.56,-.198)
  key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.bias=-.00022
  key.shadow.normalBias=.006;key.shadow.camera.near=.08
  key.shadow.autoUpdate=false;key.shadow.needsUpdate=true
  scene.add(key,key.target)
  const dustGeometry=new T.BufferGeometry()
  const pos=new Float32Array(680*3)
  for(let i=0;i<pos.length;i+=3){
    pos[i]=rd()*1.8-.9;pos[i+1]=rd()*1.71+.393;pos[i+2]=rd()*3.361-1.511
  }
  dustGeometry.setAttribute('position',new T.BufferAttribute(pos,3))
  const motes=maps.paint(32,32,c=>{
    const p=c.createRadialGradient(16,16,0,16,16,16)
    p.addColorStop(0,'#ffff');p.addColorStop(.43,'#fff5');p.addColorStop(1,'#fff0')
    c.fillStyle=p;c.fillRect(0,0,32,32)
  })
  const dust=new T.Points(dustGeometry,new T.PointsMaterial({map:motes,size:.005,color:0xffd39f,transparent:true,opacity:.34,depthWrite:false,blending:T.AdditiveBlending}))
  scene.add(dust)
  function update({camera,time,wear=0,yaw=0,pitch=0,aspect,t=-1}){
    const breath=Math.sin(time*1.59), sway=Math.cos(time*.773)
    maps.lamps.value=time
    const passing=(.27+.076*time)%1
    sweep.position.z=1.54-1.067*Math.tan(T.MathUtils.clamp((passing-.034)/.265,-1.192,1.29))
    sweep.intensity=.68*Math.exp(-(((passing-.145)/.103)**2))*T.MathUtils.smoothstep(passing,0,.055)
    camera.aspect=aspect
    const inspect=t<0?0:T.MathUtils.smootherstep(t,0,.97)*(1-T.MathUtils.smootherstep(t,1.74,3.09))
    camera.fov=aspect>2?48-4*inspect:Math.min(104,Math.max(57,2*Math.atan(Math.tan(.51)*1.48/aspect)*180/PI))
    camera.near=.012;camera.far=12
    camera.updateProjectionMatrix()
    camera.position.set(.007*sway,1.445+.005*breath,1.545-.016*wear)
    camera.rotation.set(-.181+pitch+.003*breath+.16*wear-.153*inspect,yaw+.004*sway,.003*Math.sin(time*1.05),'YXZ')
    camera.updateMatrixWorld()
    dust.position.set(.052*sway,.046*Math.sin(time*.4),.094*Math.sin(time*.238))
    visor.update({camera,time,wear,t,inspect})
  }
  return {scene,update}
}
