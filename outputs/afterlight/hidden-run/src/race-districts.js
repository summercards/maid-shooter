import * as T from 'three'
import {randomStream} from './gaussian.js'
import {blockBatch,streetTime} from './race-stone.js'
import {arcade,lantern,lettering,neon} from './race-canal.js'
import {spectator,streetLamp,bench,vendor,theatre} from './race-avenue.js'
import {riverside,crossing} from './race-riverside.js'
import {financialDistrict,weatherHarbor} from './race-harbor.js'
import {elevatedTrain} from './race-railpiles.js'
import {parkEntrance,works} from './race-park.js'
import {liberty} from './race-liberty.js'
import {beginSkyline} from './race-occlusion.js'
import {roofRun} from './race-structural.js'

const {sin,cos,PI,abs,max,floor}=Math
const stone=[0xa19788,0xb8ab96,0x998b7b,0xc1ae95,0xcbbca6,0xa59e96]
const masonry=[0x854d3d,0x6a4238,0x975438,0x724638,0x9a6a50,0x805346]
const glass=[0x586972,0x78848a,0x575f68,0x5b686f,0x869197]
const foliage=[0xce631b,0xae4314,0xdc7d17,0xe7aa2a,0xeca82d,0xe99416,0xb97717,0x8f7625]
const iron=0x313332,ash=0x625e5c,bronze=0x978674
const sample=(rand,list)=>list[floor(rand()*list.length)]

// Street-facing setbacks along the actual roof run. Distances and roof
// elevations are measured from the rails, just like the creature's feet.
const terraces=[
  [-1,4268,4315,22,22,43],[-1,4333,4375,0,11.73,24],
  [1,4378,4421,10,15.87,32],[-1,4536,4692,9,13.81,28],
  [1,4750,4950,15,13.69,31],[-1,5055,5137,0,11.74,28],
  [1,5141,5185,0,11.73,31],[1,5350,5397,0,13,29]
]
function setback(s,side){
  if(side>0&&abs(s-3822)<61)return 51
  if(s>2976&&s<3281)return 39
  if(side<0&&s>3890&&s<4120)return 76
  if(side>0&&s>4120&&s<4390)return 51
  if(s>5200&&s<5425)return 47
  for(const [p,a,z,h,x,d] of terraces){
    if(side===p&&s>a-29&&s<z+29)return x+d+9
  }
  if(side<0&&s>4370&&s<4550)return 48
  if(side>0&&s>4250&&s<4378)return 51
  if(side>0&&s>5183&&s<5440)return 47
  return 0
}
function penthouses(group,basis,track){
  const rand=randomStream(66315)
  for(const [side,from,to,h,x,d] of terraces){
    const count=Math.ceil((to-from)/16),span=(to-from)/count
    for(let j=0;j<count;j++){
      const s=from+(j+.5)*span,top=h+track.height(s)
      const b=group(s,0),a=group(s,1),mat=basis(s,x*side,0,side)
      const color=sample(rand,stone),w=span*max(1,1-side*x*(track.angle(s+3)-track.angle(s-3))/6)+.15
      const n=Math.round(top/3.35),bays=5
      b.set(mat);a.set(mat)
      b.shell(0,(top-1)*.5,-d*.5,w,top-1,d,color,bays,n,1,rand())
      b.cube(0,top-.5,-d*.5,w+.069,1,d+.125,ash)
      b.cube(0,top-.146,-d*.5,w+.192,.287,d+.548,color)
      for(let i=0;i<=bays;i++){
        const dx=(i/bays-.5)*(w-.59)
        a.cube(dx,top*.5,.154,.285,top-.62,.44,color)
        a.cube(dx,top-1.29,.23,.56,1.26,.53,bronze)
        a.cube(dx,top-1.01,.23,.683,.339,.897,color)
        if(i===bays)continue
        // Broad stone arches over the top bays, with stepped keystones.
        for(let k=0;k<10;k++){
          const r=.395*w/bays
          const point=u=>[dx+.5*(w-.59)/bays+r*cos(PI*u),top-3.049+sin(PI*u)*r,.27]
          a.beam(point(k/10),point((k+1)/10),.239,bronze)
        }
      }
      for(let i=0;i<3;i++)a.cube(0,top-1.438+i*.51,.15,w,.119,.493,bronze)
      if(x>12&&j%2===1&&(s<4500||s>5140)){
        const z=-d+3.17
        b.cube(0,top+1.51,z,7.63,3.04,4.212,ash)
        for(let i=0;i<8;i++)a.cube(0,top+.461+.304*i,z+2.15,6.91,.14,.256,iron)
      }
    }
  }
  // Light limestone tower beyond the first jump. The spire, observation
  // gallery and receding buttresses have independent silhouettes.
  const b=group(4295,0)
  b.set(basis(4306,-67,0,-1))
  let y=0
  for(const [w,n] of [[36,11],[29,9],[22,4],[17,3],[11,2]]){
    const h=n*3.37
    b.shell(0,y+h*.5,-14,w,h,w*.83,0xb3a592,Math.round(w/2.35),n,1,rand())
    for(const side of [-1,1])for(let j=0;j<=8;j++){
      const dx=(j/8-.5)*(w-.56),sz=j===0||j===8?1.11:.48
      b.cube(dx,y+h*.51,-14+side*w*.417,sz,h*1.02,.775,0xbfb1a1)
      b.cube(side*w*.5,y+h*.51,-14+dx*.83,.763,h*1.02,sz,0x918778)
    }
    b.cube(0,y+h-.59,-14,w+.86,.91,w*.83+.87,0x837769)
    y+=h
  }
  b.pole(0,y+2.66,-14,4.42,5.329,0x6e746d)
  b.emit('tip',0x596568,0,y+10.123,-14,4.534,10.37,4.534)
  b.pole(0,y+19,-14,.466,14.316,0x716960)
  b.pole(0,y+30,-14,.13,16.118,iron)
  b.emit('orb',0xff4125,0,y+38,-14,.25,.29,.25,0,0,0,3.41)
}

function parapet(b,w,d,y,color){
  for(const [h,depth,offset,c] of [[.38,.25,-.4,ash],[.35,.86,-.11,color],[.18,1.16,.14,bronze]]){
    b.cube(0,y+offset,-d*.5,w+depth,h,d+depth,c)
  }
}
function tank(b,x,h,z){
  for(const i of [-1,1])for(const k of [-1,1]){
    b.cube(x+i*1.48,h+1.4,z+k*1.48,.13,2.8,.13,iron)
    b.beam([x+i*1.48,h,z+k*1.48],[x-i*1.48,h+2.63,z+k*1.48],.097,iron)
  }
  b.pole(x,h+5.1,z,2.31,4.98,0x76584a)
  for(let j=0;j<6;j++)b.pole(x,h+2.72+j*.95,z,2.37,.1,iron)
  b.emit('tip',0x493c36,x,h+8.56,z,2.64,2.15,2.64)
  b.pole(x+2.42,h+3.9,z,.095,7.8,iron)
}
function fireEscape(b,x,h,levels,dy){
  for(let i=0;i<Math.min(8,levels-1);i++){
    const y=h+i*dy+.55
    b.cube(x,y,.72,4.74,.14,1.55,iron)
    for(const j of [-1,1]){
      b.beam([x+2.2*j,y-1.02,.01],[x+2.2*j,y,1.28],.074,iron)
      b.cube(x+2.32*j,y+.87,.78,.06,.064,1.55,iron)
    }
    b.cube(x,y+.88,1.48,4.72,.067,.07,iron)
    for(let j=0;j<13;j++)b.cube(x-2.31+j*.385,y+.404,1.48,.048,.93,.048,iron)
    const dir=i%2===0?-1:1
    for(const z of [.41,1.01])b.beam([x-1.78*dir,y,z],[x+1.78*dir,y+dy,z],.101,iron)
    for(let j=1;j<10;j++)b.cube(x+(j*.356-1.78)*dir,y+dy*j/10,.71,.35,.052,.63,iron)
  }
}

function tree(b,rand,scale,color,far=false){
  const h=scale*6
  const lean=.491*sin(74.61*scale),shift=.316*cos(95.27*scale)
  if(far)b.pole(0,h*.49,0,.238*scale,h,0x4a382c)
  else{
    b.beam([0,.02,0],[lean,h*.561,shift],.419*scale,0x48362a)
    b.beam([lean,h*.544,shift],[lean*.6,h*.96,shift*1.299],.301*scale,0x4a382c)
    for(let j=0;j<4;j++)b.beam([.77*scale*cos(j*1.57),.012,.77*scale*sin(j*1.57)],
      [lean*.38,h*.154,shift*.38],.224*scale,0x48372d)
  }
  const n=far?4:11
  for(let i=0;i<n;i++){
    const a=2.4*i,u=(i+.5)/n,r=scale*(.7+2.17*u),dx=cos(a)*r,dz=sin(a)*r
    const y=h+(1-u)*3.1*scale+rand()*1.09*scale
    if(!far){
      b.beam([lean,h*.55,shift],[dx*.66,y*.76,dz*.66],.178*scale,0x574338)
      b.beam([dx*.66,y*.76,dz*.66],[dx,y,dz],.128*scale,0x433324)
      b.beam([dx*.66,y*.76,dz*.66],[dx+sin(i*9)*.93,y*.918,dz+.75*cos(i)],.081*scale,0x493627)
    }
    const r0=(far?3.35:1.7+rand()*.58)*scale
    b.emit(far?'grove':'leaf',color,dx,y,dz,r0,r0*(.69+rand()*.64),r0,0,a,0,.73+rand()*.55)
  }
}

// Cast-iron storefronts and weathered loft blocks on the East River.
// Modelling returns and exposed roof equipment matters in the aerial pass.
function warehouse(b,a,s,w,d,base,dy,n,bays,col){
  const rand=randomStream(Math.floor(s*267)),top=base+dy*n
  const brick=sample(rand,[0x693e37,0x7a483c,0x9d6052,0x66564d])
  const trim=sample(rand,[0xb1a08d,0xb8a289,0x846d59,0x746659])
  const step=w/bays
  // Ornamental dentils, projecting lintels and coping stones.
  for(const [h,t,l,c] of [[-.98,.231,.54,brick],[-.694,.319,.71,trim],[-.38,.174,.96,col],[.187,.236,1.221,trim]]){
    b.cube(0,top+h,.203,w+.174,t,l,c)
  }
  for(let j=0;j<2*bays;j++)a.cube((j+.5)*.5*step-w*.5,top-.674,.521,.261,.58,.552,trim)
  for(const side of [-1,1]){
    const u=side*(w*.5-.41)
    b.cube(u,top*.5,.106,.659,top,.496,brick)
    for(let j=0;j<n*2;j++){
      a.cube(u,base+dy*.5*j+.31,.278,j%2?.631:.779,.435,.332,trim)
    }
    // The alley faces carry chimney flues and boarded up advertisement frames.
    const z=-d*.37
    b.cube(u,top*.52,z,1.372,top*1.118,1.821,brick)
    b.cube(u,top*1.083,z,1.54,.351,2.03,trim)
    for(let j=-1;j<=1;j++)b.pole(u,top*1.083+.44,z+.52*j,.183,.69,iron)
    const x=side*(w*.5-.895)
    a.pole(x,top*.55,.393,.081,top*.901,ash)
    for(let k=0;k<n;k++)a.cube(x,base+dy*k,.375,.23,.115,.291,iron)
  }
  const cols=rand()<.5?2:3
  for(let i=0;i<bays;i++){
    const x=(i+.5)*step-w*.5
    if(i>0&&i%cols===0){
      b.cube(x-step*.5,base+n*dy*.5,.143,.391,n*dy,.333,brick)
      b.cube(x-step*.5,base+.64,.22,.57,1.23,.486,trim)
    }
    const r=step*.365,arch=y=>[x+r*cos(y*PI),top-1.29+.53*sin(y*PI),.22]
    for(let k=0;k<7;k++)a.beam(arch(k/7),arch((k+1)/7),.237,k===3?trim:brick,0,.383)
    for(let j=0;j<n-1;j++){
      const y=base+dy*j
      if(j%3===0)a.cube(x,y+2.918,.13,.826*step,.167,.404,trim)
      if(rand()<.18){
        a.cube(x+.31,y+2.056,.109,.73,1.405,.176,0x4e4135)
        for(let k=0;k<6;k++)a.cube(x+.31,y+1.48+k*.223,.209,.676,.113,.087,0x75644d,-.282)
      }
    }
  }
  for(let j=0;j<3;j++){
    const x=(rand()-.5)*w*.64,z=-d*.645
    b.cube(x,top+.94,z,2.62,1.101,3.458,0x6c6b67)
    a.pole(x,top+1.56,z,.939,.162,iron)
    for(let i=0;i<13;i++)a.cube(x,top+1.67,z+(i-6)*.122,1.72,.035,.039,ash)
    for(let i=0;i<5;i++)a.cube(x,top+.65+i*.151,z+1.78,2.41,.067,.088,iron)
  }
  if(rand()<.66){
    const x=w*.28
    b.pole(x,top+3.51,-7,.069,6.99,ash)
    for(let i=0;i<7;i++)a.cube(x,top+6.59-i*.207,-7,2.72-.214*i,.042,.05,iron)
  }
  if(s>2020&&s<2480&&rand()<.68){
    const name=sample(rand,['COAL','BOND','FISH','PORT','CARGO','IRON','FULTON'])
    const x=-w*.41
    b.cube(x,7.31,1.474,.226,3.56,2.141,iron)
    for(const k of [-1,1]){
      b.cube(x,7.31+1.79*k,1.471,.238,.118,2.946,ash)
      for(let i=0;i<name.length;i++){
        const char=name[i],g={lit:(u,v,z,w,h,d,c,f)=>a.lit(x+k*(z+.119),v,1.481+u,d,h,w,c,f)}
        lettering(g,char,0,8.74-i*3.06/(name.length-1),.01,.546,0xef5829,1.771)
      }
    }
    b.mist(x,7.49,1.64,.61,1.78,.821,1.1,.21,.09,.193)
  }
}

function building(b,detail,rand,basis,s,side,w,low=false){
  const china=s>=3450&&s<3970,rail=s>=3970&&s<5430
  const old=china||s<2550||rand()<(rail?.48:.31)
  const style=old?0:rand()<.74?1:2
  const col=sample(rand,[masonry,stone,glass][style]),d=18+rand()*14
  const bays=Math.round(w/(old?2.86:3.22)),dy=old?3.27:3.82
  const n=low?1+floor(rand()*2):china?6+floor(rand()*6):s<2560?4+floor(rand()*5):
    rail?(rand()<.88?4+floor(rand()*6):12+floor(rand()*9)):
    old?5+floor(rand()*7):9+floor(rand()*17)
  const base=5.39,top=base+n*dy
  b.set(basis);detail.set(basis)
  b.cube(0,base*.5-.81,-d*.5,w,base+1.62,d,ash)
  b.shell(0,base+dy*n*.5,-d*.5,w,dy*n,d,col,bays,n,style,rand())
  parapet(b,w,d,top,col)
  parapet(b,w,d,base,col)
  if(s<2580)warehouse(b,detail,s,w,d,base,dy,n,bays,col)
  if(style===1&&n>=16){
    const deck=top+.19
    b.shell(0,deck+dy*2.5,-d*.5,w*.81,dy*5,d*.8,col,bays-1,5,style,rand())
    b.cube(0,deck+dy*5,-d*.5,w*.84,.64,d*.84,col)
    b.cube(0,deck+dy*5+1.26,-d*.5,w*.59,2.72,d*.52,ash)
    b.pole(0,deck+dy*5+7,-d*.5,.125,10.41,iron)
  }else{
    b.cube(-w*.23,top+1.02,-d*.54,w*.3,2.12,d*.32,ash)
    if(rand()<.58&&!low)tank(b,w*.18,top+.23,-d*.25)
  }
  for(let i=0;i<=bays;i++){
    const x=(i/bays-.5)*(w-.26)
    if(style!==0||i===0||i===bays){
      detail.cube(x,base+n*dy*.5,.105,style===1?.391:.187,n*dy,.33,col)
      if(style===1)detail.cube(x,top-1.6,.236,.51,2.27,.42,bronze)
    }
  }
  if(old&&rand()<.7)fireEscape(detail,(rand()-.5)*w*.47,base,n,dy)
  const local=randomStream(floor(s*27)+(side+1)*173)
  for(let j=0;j<Math.min(n,10);j++){
    const y=base+dy*j
    if(style===1&&j%4===2){
      detail.cube(0,y-.115,.248,w,.442,.576,col)
      detail.cube(0,y+.09,.32,w,.18,.733,bronze)
    }
    if(style===2)detail.cube(0,y,.134,w,.105,.329,iron)
    if(style===0)for(let i=0;i<bays;i++){
      const x=(i+.5-bays*.5)*w/bays
      detail.cube(x,y+.563,.096,w*.736/bays,.124,.389,bronze)
      if(local()<.105){
        detail.cube(x,y+.847,.191,.782,.465,.514,0x807f75)
        detail.cube(x,y+.851,.477,.641,.311,.086,iron)
        for(let q=0;q<3;q++)detail.cube(x,y+.729+q*.105,.527,.62,.033,.051,0x9e9c8d)
      }
    }
  }
  const cinema=!china&&!rail&&s>2570&&local()<.21
  const bright=local()<(china?.69:.28)
  for(let i=0;i<bays;i++){
    const x=(i+.5-bays*.5)*w/bays,span=w/bays
    detail.emit('glass',bright?0x392b23:0x1d2931,x,2.37,.062,span-.18,4.42,.12)
    detail.cube(x-span*.5,2.36,.14,.29,4.73,.41,col)
    detail.cube(x,2.73,.152,span,.12,.113,iron)
    detail.cube(x,1.42,.127,.077,2.88,.153,iron)
    detail.lit(x,2.93,.154,span*.82,.069,.1,china?0xff6a37:0xffda94,rand()*2+.53)
    detail.cube(x,.293,.164,span,.351,.193,ash)
    if(bright&&i%3!==1){
      const glow=sample(local,[0xffc890,0xe49755,0x60b3a9,0xf16936])
      detail.lit(x,1.674,.138,span-.263,2.013,.019,glow,.119)
      for(let j=0;j<3;j++){
        detail.cube(x,.674+j*.59,.212,span-.266,.058,.149,iron)
        for(let k=0;k<5;k++){
          const w0=local()*.23+.163,h0=local()*.29+.163
          detail.cube(x+(k-2)*span*.164,.68+j*.59+h0*.5,.183,w0,h0,.067,sample(local,[iron,col,bronze,ash]))
        }
      }
    }
  }
  const awning=sample(rand,china?[0xa21e26,0x6b171a,0x134540]:[0x53282c,0x273b36,0x1c3144,0x382e2e])
  if(cinema)theatre(detail,basis,side,local,w)
  else{
    const half=local()<.37,skirt=half?.695:1
    detail.cube(0,3.85,1.02,w*skirt-.12,.14,2.14,awning,.34)
    detail.cube(0,3.4,2.01,w*skirt-.07,.47,.15,awning)
    if(local()<.46)for(let j=-8;j<=8;j++){
      const span=skirt*w/17
      detail.cube(j*span,3.93,1.052,span*.354,.044,2.117,bronze,.34)
      detail.cube(j*span,3.4,2.094,span*.354,.443,.041,bronze)
    }
    if(!china&&s>2190&&s<3940){
      const names=['COFFEE','PARK HOTEL','BARBER','MARKET','WEST  42','GALLERY','TEA','SUBWAY','CITY BANK']
      lettering(detail,sample(local,names),0,3.43,2.135,.309,0xffecd0,.78)
    }
  }
  if(china&&!low){
    neon(detail,basis,side,floor(rand()*28),w*.34*side,7.21+rand()*2,.27)
    for(let j=0;j<5;j++)lantern(detail,(j-2)*w*.185,2.91,1.87,.707)
    detail.mist(0,2.47,1.99,w*.39,1.95,2.4,.253,.019,.007,.219)
  }
}

function avenue(group,basis,roadLevel,track){
  const rand=randomStream(583549)
  for(const side of [-1,1]){
    for(let s=1940+side*3;s<5910;s+=17.74){
      if(s>3870&&s<5460||s<2612&&(side<0||crossing(s,17))||s>2976&&s<3277)continue
      const park=s>5400,china=s>3450&&s<3970
      if(abs(s-3460)<7||abs(s-3810)<32||abs(s-3940)<8)continue
      const b=group(s,3),x=track.width(s)
      const place=(d,offset)=>{
        b.set(basis(s+d,(x+offset)*side,roadLevel(s+d)+.142,side))
      }
      place(0,1.79);streetLamp(b,park)
      if(park||rand()<.44){
        place(4.22,3.36);bench(b)
      }
      if(!park&&(china||rand()<.24)){
        place(6.32,2.832);vendor(b,rand)
      }else{
        place(7.41,2.21)
        b.pole(0,.51,0,.369,1.021,iron)
        for(const y of [.09,.85,1.02])b.pole(0,y,0,.401,.083,ash)
      }
      const count=park?8:2+floor(rand()*4)
      for(let i=0;i<count;i++){
        place(-1.289-.821*i+rand()*.193,1.04+rand()*1.51)
        spectator(b,rand,0,0,park)
      }
      if(park)continue
      if(rand()<.35){
        place(2.15,3.71)
        tree(b,rand,.41+rand()*.198,sample(rand,[0x485c31,0x5b6832,0x76662e,0x80722a]))
        b.cube(0,.17,0,1.577,.373,1.577,ash)
        b.cube(0,.363,0,1.669,.098,1.669,bronze)
      }
    }
    for(let s=5424;s<5900;s+=4){
      const b=group(s,4),x=track.width(s)
      b.set(basis(s,(x+4.423)*side,roadLevel(s),side))
      b.cube(0,.501,0,4.252,.971,.624,0x77695a)
      b.cube(0,.97,0,4.252,.197,.754,0x9d9080)
      b.cube(-2,.82,0,.616,1.71,.754,0x73655a)
      b.cube(-2,1.699,0,.792,.143,.913,bronze)
      b.cube(0,1.53,0,4.252,.082,.089,iron)
      for(let i=-8;i<=8;i++)b.cube(i*.22,1.35,0,.046,.659,.048,iron)
      for(let i=0;i<3;i++)b.emit('leaf',sample(rand,[0x686725,0x708335,0x475221]),(i-1)*1.41,.55,-1.484,1.37,.83+rand()*.734,.846)
      const near=group(s,3)
      near.set(basis(s,0,roadLevel(s)))
      for(let i=0;i<17;i++){
        const n=.045+rand()*.082
        near.emit('drift',sample(rand,foliage),side*(x*.72+rand()*9.18),.25,rand()*3.987,n,.27*n,n*1.63,rand()*PI,rand()*PI)
      }
    }
  }
}

export function buildDistricts(scene,track){
  beginSkyline()
  const rand=randomStream(80417),chunks=new Map()
  const statue=liberty(scene,track)
  const group=(s,layer)=>{
    const segment=floor(s/132),key=segment*5+layer
    if(!chunks.has(key)){
      const g=new T.Group()
      g.name=['Avenue','Retail','Skyline','Street life','Park'][layer]+' '+segment
      scene.add(g);chunks.set(key,{g,b:blockBatch(g),s:segment*132,layer})
    }
    return chunks.get(key).b
  }
  const basis=(s,x=0,y=0,side=0)=>new T.Matrix4().makeRotationY(-track.angle(s)-side*PI*.5)
    .setPosition(track.at(s,x,y-track.height(s)))
  const roadLevel=s=>s<5420?3.1:track.height(s)
  riverside(group,basis,track)
  financialDistrict(group,basis,track)
  elevatedTrain(group,basis,track)
  works(group,basis)
  parkEntrance(group,basis,track,tree,foliage)
  avenue(group,basis,roadLevel,track)
  penthouses(group,basis,track)
  const smash=roofRun(scene,track,basis)
  // Check every backdrop against the whole ribbon, including hairpins.
  const stations=[]
  for(let s=1200;s<=6090;s+=10)stations.push(track.at(s))
  const origin=track.at(3860),a=track.angle(3860)
  const empire=new T.Vector3(sin(a),0,-cos(a)).multiplyScalar(354).add(origin)
  function towerSight(p){
    const dx=p.x-origin.x,dz=p.z-origin.z
    const f=dx*sin(a)-dz*cos(a)
    return Math.hypot(p.x-empire.x,p.z-empire.z)<69||
       (f>12&&f<398&&Math.abs(dx*cos(a)+dz*sin(a))<35+.15*f)
  }
  for(let s=1710;s<=6090;s+=42){
    const b=group(s,2)
    for(let i=0;i<7;i++){
      const x=(i%2?1:-1)*(64+56*floor(i*.5)+rand()*27),u=s+rand()*36
      if(x<0&&u<2660)continue
      const p=track.at(u,x)
      if((u>3740&&u<4380)&&towerSight(p))continue
      const clearance=u>5350?151:u>4210&&u<5230?100:51
      if(crossing(u,33)&&x<153)continue
      if(stations.some(pt=>(p.x-pt.x)**2+(p.z-pt.z)**2<clearance**2))continue
      const w=21+rand()*21,d=22+rand()*14
      const style=rand()<.38?2:rand()<.63?1:0,col=sample(rand,[masonry,stone,glass][style])
      const reduce=u>3810&&u<4350&&x<0
      const levels=8+floor(rand()**1.4*(reduce?5:style===0?16:43)),height=levels*3.51
      // Consume the same seed sequence in all districts when substituting
      // the hand-built harbour skyline for the generic background blocks.
      const shore=u<2650,id=rand()
      b.set(basis(u,x))
      if(!shore){
        b.shell(0,height*.5,0,w,height,d,col,Math.round(w/3.2),levels,style,id)
        b.cube(0,height+.2,0,w+.9,.71,d+.9,col)
      }
      if(rand()<.65){
        const topID=rand(),antenna=rand()<.36
        if(!shore){
          b.shell(0,height+6.95,0,w*.76,14,d*.71,col,Math.round(w/4.25),4,style,topID)
          b.cube(0,height+15.3,0,w*.55,2.72,d*.52,ash)
          if(antenna)b.pole(0,height+24,0,.248,21,iron)
        }
      }
    }
  }
  for(let s=1765;s<6000;s+=10){
    const b=group(s,0),y=roadLevel(s)
    // A void beneath the construction pit must stay open at every steering
    // angle. Foundations on both sides deliberately stop at the excavation.
    const excavate=s>3088&&s<3164
    b.set(basis(s))
    if(s>=2600&&!excavate)b.cube(0,.348,0,274,4.3,13.97,s>=5430?0x605730:0x373331)
    for(const side of [-1,1]){
      if(side<0&&s<2600||crossing(s,13))continue
      if(excavate){
        b.set(basis(s,28*side,0));b.cube(0,.71,0,37,3.32,14,0x54483b)
      }
      b.set(basis(s,(track.width(s)+5.19)*side,y))
      if(s<3920||s>5565)b.emit('slab',s<5430?0x77736a:0x938469,0,-.73,0,10.18,1.72,11.49)
    }
  }
  for(const side of [-1,1]){
    for(let s=side>0?1725:2613;s<=5410;){
      const w=16.2+rand()*12
      const quay=s<1800?27*(1-T.MathUtils.smoothstep(s,1710,1800)):0
      const x=max(track.width(s)+5.61+quay,setback(s,side))+rand()*1.82
      const blind=s>3850&&s<4190&&towerSight(track.at(s,x*side))
      if(!blind&&!crossing(s,11+w*.51)&&!(s>3758&&s<3883&&side>0)&&!(side<0&&s<2662)){
        building(group(s,0),group(s,1),rand,basis(s,x*side,roadLevel(s),side),s,side,w)
      }
      if(s>3847&&s<4040&&(blind||side>0&&s<3890||s>3890&&side<0)){
        const local=randomStream(floor(s*91))
        building(group(s,0),group(s,1),local,basis(s,(track.width(s)+7.54)*side,3.1,side),s,side,w-.6,true)
      }
      s+=w+(rand()<.22?9.6:1.08)
    }
    for(let s=5432;s<5960;s+=8){
      const b=group(s,4)
      for(let i=0;i<5;i++){
        // The first treetops are level with the descending chase camera.
        const margin=5.42*(1-T.MathUtils.smoothstep(s,5454,5515))
        const x=track.width(s)+4.1+margin+i*11+rand()*4
        b.set(basis(s+rand()*6,x*side,i===0?roadLevel(s):0))
        tree(b,rand,.88+rand()*.91,sample(rand,foliage),i>0)
      }
    }
  }
  for(let s=3460;s<=3789;s+=24){
    const b=group(s,1)
    b.set(basis(s,0,track.height(s)))
    arcade(b,track.width(s),s===3460)
  }
  for(const item of chunks.values()){
    item.b.finish()
    if(item.s>=1584&&item.s<2640)weatherHarbor(item.g)
    delete item.b
  }
  const ahead=[850,236,1320,146,518],behind=[372,184,560,153,171]
  const update=(s,t=0,game)=>{
    statue.visible=s<840
    streetTime(t)
    smash(s,t,game)
    for(const {g,s:start,layer} of chunks.values()){
      g.visible=s>=start-ahead[layer]&&s<=start+behind[layer]
    }
  }
  update(0,0)
  return update
}
