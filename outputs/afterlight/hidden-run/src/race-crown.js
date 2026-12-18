import * as T from 'three'
import {joint,ss,lerp,sin,cos,PI,V} from './race-anatomy.js'
import {kit} from './games-core.js'
import {randomStream,SplatBuilder} from './gaussian.js'

// The machine rooms and observation terraces rise to 137 m. The right
// shoulder of the terminal step gives the animal a ledge beside the spire.
export function empire(parent,track){
  const pedestal=joint(parent,'Empire State • limestone and nickel')
  const heading=track.angle(3860)
  const summit=track.at(3860).addScaledVector(V(sin(heading),0,-cos(heading)),354)
  summit.y=137
  pedestal.position.copy(summit);pedestal.position.y=0
  pedestal.rotation.y=-heading
  const b=kit(pedestal),r=randomStream(7915)
  const stone=0xbca284,edge=0xd8bd9b,mid=0x89715f,alum=0xaaa19a,bronze=0x6b5240,glass=0x283138
  const floors=[[.06,16,59,48,17],[16,29,52,41,15],[29,45,46,37,13],[45,102,37,32,11],
    [102,114,32,26,9],[114,125,27,24,7],[125,137,21,18,7]]
  for(const [lo,hi,w,d,n] of floors){
    const h=hi-lo,y=(lo+hi)*.5
    b.box(mid,0,y,0,w,h,d)
    for(const s of [-1,1]){
      for(const face of [0,1]){
        const W=face?d:w,D=face?w:d
        const p=(c,x,v,z,dx,dy,dz,l=0)=>face?
          b.box(c,z*s,v,x,dz,dy,dx,0,0,0,l):b.box(c,x,v,z*s,dx,dy,dz,0,0,0,l)
        const m=face?n-2:n,step=(W-1.1)/m
        p(edge,0,hi-.24,D/2+.08,W+.6,.46,.35)
        p(bronze,0,hi-1.28,D/2+.12,W,.74,.47)
        for(let i=0;i<m;i++){
          const x=step*(i-(m-1)*.5)
          p(glass,x,y-.61,D/2+.035,step*.77,h-1.72,.25)
          p(stone,x-step*.5,y-.15,D/2+.16,step*.32,h-.28,.68)
          p(edge,x-step*.5,y,D/2+.39,.37,h,.49)
          const count=Math.round(h/3.15)
          for(let j=0;j<count;j++){
            const v=lo+(h-1.4)*j/count
            p(bronze,x,v+.18,D/2+.18,step*.72,.49,.16)
            if(r()<.185)p(0xf6b878,x,v+1.49,D/2+.17,step*.54,1.26,.084,.73)
          }
        }
        p(stone,0,y-.8,D/2+.335,step*.159,h-1.54,.35)
        for(const side of [-1,1]){
          p(stone,side*(W*.5-.71),y,D/2+.29,1.49,h,.893)
          p(edge,side*(W*.5-.98),y,D/2+.68,.25,h,.394)
          p(edge,side*(W*.5-.34),y,D/2+.68,.27,h,.394)
        }
      }
    }
  }
  // Observation deck, vertical pier caps and radial Art Deco fins.
  b.box(stone,0,136.32,0,22.6,1.35,19.31)
  for(const side of [-1,1])for(let j=0;j<5;j++){
    const x=side*(6.31+j*1.09)
    b.beam(stone,[x,126.9,-8.91],[x,135.97,-9.52],.73)
    b.beam(edge,[x,130,-8.5],[x,136.42,-9.59],.59)
  }
  for(const [y,radius,h,c] of [[137.5,8.3,1,stone],[138.26,6.34,.61,bronze],[141.29,5.5,5.79,edge],
    [144.38,5.94,.46,alum],[148.21,3.95,7.91,alum],[153,3.12,3.73,mid],[155,2.45,2.41,stone],
    [157.88,1.54,4.93,alum],[162.87,.83,6.03,bronze],[169.82,.44,8.44,alum]]){
    b.cyl(c,0,y,0,radius,h)
  }
  for(let i=0;i<24;i++){
    const x=sin(i*PI/12),z=cos(i*PI/12)
    b.cyl(bronze,x*5.46,141.18,z*5.46,.248,5.67)
    b.beam(alum,[x*5.65,144,z*5.65],[x*3.34,153.78,z*3.34],.27)
    b.beam(mid,[x*2.62,154,z*2.62],[x*.66,165,z*.66],.153)
  }
  for(let i=0;i<18;i++)b.cyl(i%2?alum:bronze,0,156+i*.82,0,Math.max(.84,2.51-.143*i),.18)
  b.cyl(alum,0,175.3,0,.184,4.7)
  b.ball(0xff3718,0,177.63,0,.49,.77,.49,8.1)
  // Stepped maintenance terraces support the feet at the two sides of the mast.
  for(const side of [-1,1]){
    b.box(mid,side*12.1,129.84,0,8.7,9.8,17.9)
    b.box(stone,side*12.1,135.12,0,9.31,.74,18.8)
    for(let i=0;i<6;i++){
      const x=side*(9.67+1.08*i)
      b.box(glass,x,130.5,8.99,.91,7.75,.28)
      b.box(alum,x+.46*side,130.54,9.17,.17,8.49,.42)
    }
  }
  b.finish()
  const beacon=new SplatBuilder()
  beacon.add(0,177.63,0,1.7,1.24,1.43,[0,0,0],4,.25,.018,.56)
  const glow=beacon.finish(pedestal)
  // A local frame: +Z faces the last shopping street, +X the rising rails.
  const landing=V(9.91,-1.39,5.21).applyQuaternion(pedestal.quaternion).add(summit)
  return {summit,landing,heading,step(s,t){
    pedestal.visible=s>=3160&&s<4440
    if(pedestal.visible)glow(t,.1+.9*ss(sin(6.21*t),.15,.93))
  }}
}

// A glazed corner bay physically comes apart around a central masonry pier.
// Bricks, lintels, joists and shards all start where they were on the facade.
export function fracture(parent,track){
  const root=joint(parent,'Shattered corner of the mercantile hall')
  track.pose(root,3822,17,0);root.rotateY(-PI*.5)
  const b=kit(root),r=randomStream(3541)
  const brick=0x713b2e,stone=0xac8866,ink=0x211e1e,pots=0x43342e
  for(const e of [-1,1]){
    const x=13.98*e
    b.box(brick,x,14.55,-10.16,5.9,30.41,20.13)
    // Side returns also face the car until the very last moment of the turn.
    for(let j=0;j<7;j++){
      const v=2.15+4.03*j
      b.box(stone,e*16.94,v+1.79,-10,.57,.41,20.17)
      b.box(ink,e*16.94,v-1.69,-10,.36,.14,20.03)
      for(let k=0;k<5;k++){
        const z=-2.44-3.64*k
        b.box(pots,e*16.97,v,z,.21,3.07,2.91)
        b.box((k+j)%5?0x15222e:0x674333,e*17.11,v,z,.121,2.75,2.47)
        b.box(ink,e*17.21,v,z,.146,2.75,.103)
        b.box(pots,e*17.22,v+.57,z,.138,.13,2.54)
        b.box(brick,e*17.04,v,z+1.74,.71,3.74,.45)
        b.box(stone,e*17.16,v-1.41,z,.76,.24,2.96)
        if(k===3&&j>0){
          b.box(ink,e*17.89,v-1.28,z,2.1,.18,3.33)
          for(let n=0;n<12;n++)b.box(ink,e*18.86,v-.79,z+n*.28-1.52,.046,1.09,.046)
          b.box(ink,e*18.86,v-.23,z,.079,.117,3.43)
          b.beam(ink,[18*e,v-1.28,z-1.1],[18*e,v-5.31,z+1.1],.32)
        }
      }
    }
    for(let j=0;j<7;j++){
      const y=2.14+j*4.03
      for(const side of [-1,1]){
        b.box(0x202629,x+side*1.1,y,.11,1.77,2.99,.38)
        b.box(0x875135,x+side*1.1,y-.11,.35,1.83,.116,.21)
        b.box(0x5c4942,x+side*1.1,y,.36,.148,2.89,.21)
        b.box(stone,x+side*1.1,y+1.53,.18,2.14,.28,.66)
      }
      b.box(ink,x,y-1.43,.55,5.86,.22,1.32)
      b.box(stone,x,y-1.32,.34,5.93,.16,1.81)
      for(let i=0;i<6;i++)b.box(stone,x-2.42+i*.93,y-1.13,.93,.29,.51,.26)
      b.box(stone,x+2.63*e,y,.24,.61,4,.49)
      b.box(stone,x-2.63*e,y,.24,.61,4,.49)
    }
    b.box(0xaa271d,x,5.17,1.42,5.26,.51,3.61,-.124)
    // Floors torn away from the fire wall. The projecting ends of the
    // beams expose their flanges, extinguished rooms and service ducts.
    b.box(0x342d2d,e*11.008,12,-10.25,.1,24.05,19.94)
    for(let level=0;level<6;level++){
      const h=level*4.03
      b.box(0x251e1d,e*10.46,h+.035,-10.26,1.64,.48,19.91)
      for(let i=0;i<7;i++){
        const z=-1.46-i*2.84,w=.7+r()*2.61
        b.box(0x453731,e*10.96,h+1.91,z,.32,3.77,2.22)
        b.box(0x241f21,e*10.76,h+1.603,z,.157,2.88,1.54)
        b.box(0x6a5952,e*10.68,h+3.023,z,.18,.31,2.34)
        b.box(0x1a1818,e*10.54,h+3.473,z,.18,.133,2.86)
        b.box(0x5e4a38,e*(11.11-.5*w),h+.047,z,w,.35,2.86)
        b.box(0x352421,e*(10.92-.5*w),h-.16,z,w,.357,.257,0,0,e*(r()-.5)*.15)
        b.box(0x696053,e*(10.93-.5*w),h-.051,z,w,.081,.415)
        b.box(0x43332b,e*(10.98-.5*w),h-.36,z,w,.081,.415)
        for(let k=0;k<4;k++){
          const x=e*(10.98-w)
          b.beam(0x2f2520,[x+e*.46,h,z+k*.51-1.1],[x-.83*e,h-.62*r(),z+k*.51-.97],.058)
        }
        b.box(0xff9f47,e*10.36,h+3.31,z,.43,.15,1.08,0,0,0,r()>.77?3.59:.56)
      }
      b.cyl(0x8c8172,e*10.31,h+1.94,-3.89,.18,4.07)
      for(const j of [1.07,2.93])b.cyl(0x504137,e*10.31,h+j,-3.89,.23,.114)
    }
    for(let k=0;k<31;k++){
      const v=k*.77,w=.35+2.71*r()
      b.box(k%3?brick:stone,e*(11.17-.5*w),v,-1.82+r()*.7,w,.81,3.21,0,.08*r(),.24*(r()-.5))
    }
  }
  b.box(brick,0,27.36,-10.36,31,6.63,20.39)
  b.box(0x201b1b,0,11.91,-23.72,22.19,24.38,.54)
  for(let i=0;i<13;i++){
    const x=-10.7+i*1.79
    b.box(ink,x,24.03,-10.1,.39,.59,20.14)
    b.box(0x6d5444,x,24.54,-.275,1.77,1.03,.22)
    for(let j=0;j<4;j++)b.box(ink,x+.4*j-.67,23.24,-.36,.056,1.46*r(),.069,.51*r())
  }
  b.box(pots,0,30.92,-3.47,35.87,.51,9.84)
  b.box(stone,0,30.34,-3.47,34.06,.71,9.19)
  for(let j=-9;j<=9;j++){
    b.box(0x252730,j*1.7,27.31,.14,1.26,3.63,.36)
    b.box(stone,j*1.7,28.96,.17,1.55,.45,.52)
    b.box(stone,j*1.7,25.18,.17,1.71,.56,.49)
  }
  b.finish()
  const debris=[]
  const add=(x,y,z,w,h,d,c)=>{
    const gate=ss(Math.hypot(x*.76,y-12.6),1,16)
    debris.push({x,y,z,w,h,d,c,trigger:.18+gate*.39+r()*.08,xv:x*.37+(r()-.5)*5,
      yv:3+r()*7,zv:(3+r()**1.8*11)*(1-.41*gate),rv:r()*6-3,rx:r()*8-4,ry:r()*7-3.5})
  }
  for(let j=0;j<6;j++)for(let i=-4;i<=4;i++){
    const y=j*4+2.07,x=i*2.44
    add(x,y-1.89,.01,2.43,.43,.72,stone)
    add(x-1.01,y,0,.52,3.63,.48,brick)
    add(x-.04,y,0,.112,3.61,.29,pots)
    for(const q of [-1,1])for(const k of [-1,1])
      add(x+q*.417,y+.84*k,-.156,.82,1.64,.1,r()<.27?0x4e4940:0x161c24)
    add(x,y,.087,2,.119,.32,ink)
    add(x,y-1.43,.17,2.28,.44,.63,brick)
    for(let n=0;n<3;n++)add(x+n*.74-.73,y+1.72,.14,.73,.41,.77,r()<.61?0x713325:0x854a3a)
  }
  const mesh=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshStandardMaterial({roughness:.65}),debris.length)
  mesh.frustumCulled=false;root.add(mesh)
  const o=new T.Object3D()
  debris.forEach(({c},i)=>mesh.setColorAt(i,new T.Color(c)))
  const smoke=new SplatBuilder(),bank=joint(root,'Plaster haze')
  for(let j=0;j<170;j++){
    const w=.46+r()**2*2.04,v=.085+.17*r()
    smoke.add((r()-.5)*23,r()*17.81,r()*4.77,w,1.2*w,w,[0,r(),r()],v*1.06,v,v*.89,.23)
  }
  const update=smoke.finish(bank)
  let previous=NaN
  return (s,t,age=-1)=>{
    root.visible=s>3450&&s<4180
    if(!root.visible)return
    const phase=ss(age,.16,1.61)
    bank.position.set(0,phase*2.6,phase*6.5)
    bank.scale.set(1+.61*phase,1+.21*phase,1+.43*phase)
    update(t,ss(age,.16,.43)*(1-ss(age,.82,3.15)))
    // A stopped or reversing driver sees the settled breach. The destruction
    // clock only restarts with a new grid, never on a second approach.
    const stamp=Math.min(4,age)
    if(stamp===previous)return
    previous=stamp
    for(let i=0;i<debris.length;i++){
      const e=debris[i],u=Math.max(0,stamp-e.trigger)
      const floor=.025+Math.min(e.h,e.d)*.45
      const y=e.y+e.yv*u-9.8*u*u
      const k=(e.yv+Math.sqrt(e.yv*e.yv+39.2*e.y))/19.6
      const dt=Math.min(k,u),small=ss(u,k+.13,k+.41)
      o.position.set(e.x+dt*e.xv,Math.max(floor,y),e.z+dt*e.zv)
      o.rotation.set(dt*e.rx,dt*e.ry,dt*e.rv)
      o.scale.set(e.w,e.h,e.d).multiplyScalar(1-.948*small)
      o.updateMatrix();mesh.setMatrixAt(i,o.matrix)
    }
    mesh.instanceMatrix.needsUpdate=true
  }
}
