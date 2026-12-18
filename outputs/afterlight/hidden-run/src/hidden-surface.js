import * as T from 'three'
import {makeVehicle} from './race-vehicles.js'
import {makeFreight} from './race-freight.js'
import {sampleTruck} from './race-truck-motion.js'
import {transit} from './race-transit.js'
import {kit,node} from './games-core.js'
import {randomStream} from './gaussian.js'

const {cos,sin,PI,abs,min,max}=Math
const {smoothstep:ss,clamp}=T.MathUtils
const steel=0x625c56, light=0x96918a, black=0x252c32, oxide=0x66332b
const deck=8.02
const strikeSites=[267,456,828,1160,1360,1491,1592]
function place(o,path,s,x,h){
  path.at(s,x,h,o.position)
  o.rotation.set(0,-path.angle(s),0,'YXZ')
  return o
}

// Position each rail head and fishing plate in track coordinates. The central
// spans are open, so only the rails, wheels and sleepers silhouette the sky.
function steelwork(root,path){
  const spans=[]
  for(const [start,end] of [[128,560],[1050,1620]]){
    const rail=start>1000, offset=rail?-2.63:2.15
    for(let q=start;q<end;q+=96){
      const group=node(root),b=kit(group)
      spans.push({group,q})
      const p=(s,x,y)=>path.at(s,offset+x,y).toArray()
      for(let s=q;s<min(end,q+96);s+=3){
        const gap=rail&&strikeSites.some(at=>abs(s+1.5-at)<5.4)
        if(gap)continue
        const span=(x,y,w,h,c)=>b.beam(c,p(s,x,y),p(s+3.05,x,y),w,0,h)
        for(const side of [-1,1]){
          const x=side*(rail?1.18:.816)
          span(x,10.22,.142,.079,light)
          span(x,10.06,.064,.21,steel)
          span(x,9.96,.21,.045,black)
          if(rail&&s%6===0){
            b.box(steel,...p(s,x,10.04),.21,.24,.44,0,-path.angle(s))
            b.box(0xffb065,...p(s,x,9.91),.122,.054,.26,0,-path.angle(s),0,2.25)
          }
        }
        if(rail){
          b.beam(0x463731,p(s,-1.72,9.79),p(s,1.72,9.79),.21,0,.19)
          if(!(s%12))b.beam(black,p(s,-4.5,9.51),p(s,4.83,9.51),.26,0,.28)
        }else if(!(s%12)){
          b.beam(steel,p(s,-2.5,9.79),p(s,2.55,9.79),.17,0,.18)
          for(const side of [-1,1])b.beam(oxide,p(s,side*2.4,9.7),p(s+6,side*5.62,9.7),.132)
        }
      }
      b.finish()
    }
  }
  // Short lengths of proper ridge tiles, swept eaves and lantern chains
  // frame the sight line at Chinatown without roofing the whole station.
  for(const q of [782,862,1018]){
    const group=place(node(root),path,q,0,0),b=kit(group)
    spans.push({group,q})
    for(const side of [-1,1]){
      b.cyl(0x8c2918,side*5.3,14.7,0,.28,12.72)
      for(const y of [10,10.46,16.96,17.36,20.85])b.cyl(0xdca44c,side*5.3,y,0,.346,.134)
      b.beam(oxide,[side*5.29,15.84,0],[side*3.28,18.18,0],.184)
      for(let i=0;i<4;i++){
        const x=side*(1.54+i*1.58),y=18.2+.68*(i/3)**2
        b.cyl(black,x,y-1.37,0,.023,2.74)
        b.ball(0xe63f19,x,y-2.95,0,.38,.54,.38,1.1)
        for(const m of [-1,1])b.cyl(0xffab38,x,y-2.95+m*.461,0,.247,.095,0,0,0,1.26)
        b.cyl(0xce6c21,x,y-3.69,0,.038,.55)
      }
    }
    b.box(0x833322,0,18.34,0,12.38,.58,.61)
    for(let i=-24;i<=24;i++){
      const x=i*.341,y=19.69+.94*(x/8.2)**4
      for(const side of [-1,1]){
        b.rod(0x415d56,[x,y,0],[x,y-.853,side*1.68],.176)
        b.rod(0xe0a14e,[x,y-.85,side*1.64],[x,y-.91,side*1.76],.128)
      }
    }
    b.finish()
  }
  return s=>{for(const {group,q} of spans)group.visible=s>q-175&&s<q+169}
}

function iShade(kind){return kind==='black'?0x64c7ff:0xff7632}
function traffic(root,path){
  const tram={s:0,active:false,level:0,lo:1035,hi:1600,x:-2.63}
  const above={player:{s:0},trucks:[],trams:[tram]}
  const trains=transit(node(root),{
    pose:(o,s,x)=>place(o,path,s,x,10.29),height:()=>10.29
  },above)
  const truck=makeFreight(),tow={index:0}
  root.add(truck)
  const crossings=[{q:519,start:436},{q:846,start:766}]
  const traffic=[['sports',3],['black',8],['truck',5],['classic',4]].map(([kind,seed])=>{
    const car=makeVehicle(kind,seed)
    root.add(car)
    const trim=kit(car)
    for(const side of [-1,1]){
      trim.box(0x442f1e,.57*side,.24,1.83,.42,.084,.45)
      trim.cyl(0x88999a,.57*side,.223,2.08,.092,.52,PI/2)
      trim.cyl(iShade(kind),.57*side,.223,2.348,.07,.028,PI/2,0,0,6.21)
      trim.box(iShade(kind),.74*side,.133,0,.046,.031,1.86,0,0,0,1.8)
    }
    trim.finish()
    car.traverse(o=>{if(o.name==='Tire contact patches')o.visible=false})
    return car
  })
  truck.traverse(m=>{if(m.name==='Tire contact patches')m.visible=false})
  return (t,s,age)=>{
    const ride=age(1029)
    tram.active=ride>=0&&s<1392
    tram.s=1246-ride*22
    above.player.s=s;trains()
    const road=crossings.find(c=>s>=c.start&&s<c.q+65)
    truck.visible=!!road
    if(road){
      const a=sampleTruck(tow,age(road.start))
      truck.visible=a.active
      place(truck,path,road.q,0,9.6)
      truck.userData.drive(a)
    }
    for(let i=0;i<traffic.length;i++){
      const car=traffic[i],start=i===2?271:i===3?676:106+i*8,dt=age(start)
      // A convoy races on the upper deck. A second car overtakes it and
      // launches across the breach, exposing its articulated running gear.
      const forward=i!==2,velocity=[33.7,39.8,-16,32.65][i]
      const q=start+[20,4.3,105,27][i]+dt*velocity
      const diff=q-s
      car.visible=dt>=0&&diff>-65&&diff<136&&q>98&&q<(i===3?1029:566)
      if(!car.visible)continue
      const cut=i===3?848:i===2?332:i===1?263:456
      const f=clamp((q-cut+31)/62,0,1),arc=4*f*(1-f),flip=ss(f,.12,.94)
      const x=(i===1?-2.15:2.15)*(1-2*flip)
      place(car,path,q,x,10.33+arc*(i===2?2.21:3.07))
      car.rotateY((forward?0:PI)+.116*arc*(i%2?1:-1))
      car.rotateX((forward?1:-1)*.219*(1-2*f)*ss(f,0,.18)*(1-ss(f,.84,1)))
      car.rotateZ((i===2?.32:i===1?-.51:-.092)*arc)
      car.userData.turns.setScalar(-q/(i===2?.65:.32))
      car.userData.drive(q,.038*arc,0,arc*.46,0,t,6,abs(velocity),5160)
    }
  }
}

function fractures(root,path){
 const rand=randomStream(67954),pivot=new T.Object3D(),pieces=[]
 const slab=new T.InstancedMesh(new T.DodecahedronGeometry(1,0),new T.MeshStandardMaterial({roughness:.82,metalness:.06}),138)
 const rod=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshStandardMaterial({roughness:.46,metalness:.58}),58)
 const flash=new T.InstancedMesh(new T.TetrahedronGeometry(),new T.MeshBasicMaterial({color:0xffc57e,transparent:true,blending:T.AdditiveBlending,depthWrite:false}),124)
 const wakes=new T.InstancedMesh(new T.TorusGeometry(1,.013,5,26),new T.MeshBasicMaterial({color:0x4ae38b,transparent:true,blending:T.AdditiveBlending,opacity:.76,depthWrite:false}),48)
 const items=[slab,rod,flash,wakes]
 for(const m of items){root.add(m);m.frustumCulled=false}
 for(let i=0;i<69;i++){
   const r=.053+rand()**3*.51
   pieces.push({x:(rand()-.5)*5,z:rand()*9-4.5,y:1.79+rand()*1.3,r,vx:rand()*13-6,vz:rand()*15-6,
    vy:rand()*4-.85,d:rand()*.32,turn:rand()*9+1,side:rand()>.5?1:-1})
 }
 for(let i=0;i<138;i++)slab.setColorAt(i,new T.Color([0x605851,0xbfaf94,0x8d7562,0x776d66][i%4]))
 for(let i=0;i<58;i++)rod.setColorAt(i,new T.Color([0x803b24,0x696462,0x2b3234,0x997f66][i%4]))
 for(let i=0;i<124;i++)flash.setColorAt(i,new T.Color(3.2+rand()*4,1+rand()*3,.51))
 function emit(m,q,x,y,w,h,d,rx,ry,rz){
   if(m.count>=m.instanceMatrix.count)return
   path.at(q,x,deck+y,pivot.position)
   pivot.rotation.set(rx,ry-path.angle(q),rz,'YXZ')
   pivot.scale.set(w,h,d);pivot.updateMatrix();m.setMatrixAt(m.count++,pivot.matrix)
 }
 return (s,age)=>{
   for(const m of items)m.count=0
   for(const site of strikeSites){
     if(abs(s-site)>119)continue
     const railway=site>1000,offset=railway?-2.63:0
     const t=age(site-36)
     if(railway)for(let i=-1;i<=1;i+=2){
       const tilt=.54*ss(t,.03,.54)*(1-.22*ss(t,.55,.72))
       for(const sign of [-1,1]){
         const q=site+i*(5.34-2.62*cos(tilt))
         emit(rod,q,offset+sign*1.18,2.11+2.62*sin(tilt),.16,.26,5.29,-i*tilt,0,0)
       }
       for(let j=0;j<3;j++){
        const u=.61+1.87*j
        emit(rod,site+i*(5.34-u*cos(tilt)),offset,1.74+u*sin(tilt),3.51,.22,.28,-i*tilt,0,0)
       }
     }
     if(t<0||t>3.5)continue
     for(let i=0;i<pieces.length;i++){
       const p=pieces[i],a=t-p.d
       if(a<0)continue
       const impact=(p.vy+Math.sqrt(p.vy*p.vy+19.62*p.y))/9.81
       const k=max(0,a-impact)
       const u=min(a,impact)+.37*(1-Math.exp(-k*2))
       const x=clamp(offset+p.x+p.vx*u,-10.6,10.6),q=site+p.z+p.vz*u
       const y=k>0?max(0,2.2*k-4.905*k*k):p.y+p.vy*a-4.905*a*a
       const r=p.r*(1-ss(k,1.04,1.82)),v=p.turn*u*p.side
       if(r>.006)emit(slab,q,x,y+r+.04,r,r*.75,r*.86,v,v*.37,v*.61)
       if(i<10&&r>.006)emit(rod,q+.2,x,y+.58,.066+r*.24,.083,1.12,v*.55,-v,v*.42)
       if(k>.01&&k<.49&&i%3===0){
         const radius=.14+3.21*k
         emit(wakes,site+p.z+p.vz*impact,offset+p.x+p.vx*impact,.033,radius,radius,radius,PI/2,0,0)
       }
       if(k>0&&k<.41&&i<31)for(const side of [-1,1]){
         const speed=1-ss(k,.017,.41)
         emit(flash,q+side*k*4.91,x+side*p.vx*k*.52,.054+sin(k*7.36)*.28,
          .042*speed,.032*speed,.36*speed,-.27+.53*k,p.vx*.16,p.side)
       }
     }
   }
   for(const m of items){m.visible=m.count>0;if(m.visible)m.instanceMatrix.needsUpdate=true}
 }
}

// Nothing here registers a collider. The surface incidents have their own
// clocks, so a stopped player sees a falling chunk finish its bounce.
export function makeSurface(parent,path){
  const root=node(parent),detail=steelwork(root,path),cars=traffic(root,path),damage=fractures(root,path)
  const births=new Map()
  let last=-Infinity,prev=0,now=0
  function age(at){
    if(prev<at)return -1
    if(!births.has(at))births.set(at,now)
    return now-births.get(at)
  }
  return (time,s)=>{
    if(time<last||s<prev-1)births.clear()
    last=now=time;prev=s
    root.visible=s>18&&s<1648
    if(!root.visible)return
    detail(s);cars(time,s,age);damage(s,age)
  }
}