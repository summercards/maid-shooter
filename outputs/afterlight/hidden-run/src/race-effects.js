import * as T from 'three'
import {bridgeFire} from './race-fire.js'
import {endCollapse} from './race-collapse.js'
import {SplatBuilder,randomStream} from './gaussian.js'
const {smoothstep:ss}=T.MathUtils
const group=p=>{const g=new T.Group();p.add(g);return g}
function burst(parent,seed,fire,smash){
  const root=group(parent),cloud=group(root),smoke=group(root),random=randomStream(seed),r=()=>random()*2-1
  const hot=new SplatBuilder(),dust=new SplatBuilder()
  for(let i=0;i<29;i++){
    const x=r()*3.6,y=random()*4,z=r()*4.5,size=.6+random()*1.35
    for(let j=0;j<15;j++){
      const a=x+r()*size,b=y+r()*size,c=z+r()*size,w=(.2+random()**2*.78)*size
      const heat=random()**3
      if(fire)hot.add(a,b,c,w,1.29*w,w,[r(),r(),r()],1.7+8*heat,.12+2.3*heat,.018+heat*.25,.19+.29*heat)
      const shade=(.4+.63*random())*(fire?.027:smash?.23:.34)
      dust.add(a,b,c,w*1.35,w*1.19,w,[r(),r(),r()],shade,shade*.9,shade*.87,.34)
    }
  }
  const glow=fire?hot.finish(cloud):null,ash=dust.finish(smoke)
  const n=152,stone=new T.InstancedMesh(new T.DodecahedronGeometry(),new T.MeshStandardMaterial({roughness:.83,flatShading:true}),n)
  root.add(stone);stone.frustumCulled=false
  const temp=new T.Object3D(),vel=[]
  for(let k=0;k<n;k++){
    const v=random()*17+4,a=random()*6.28
    vel.push([Math.cos(a)*v,random()*19+3,Math.sin(a)*v,random()**4*.44+.046,r()*3,r()*3])
    stone.setColorAt(k,new T.Color().setScalar(.021+.16*random()))
  }
  let sparks
  if(fire||smash){
    sparks=new T.InstancedMesh(new T.OctahedronGeometry(),new T.MeshBasicMaterial({color:new T.Color(12,2.25,.23)}),n)
    for(let i=0;i<n;i++)sparks.setColorAt(i,new T.Color(1,.37+.74*random(),.63*random()))
    sparks.frustumCulled=false;root.add(sparks)
  }
  return {root,step(t){
    root.visible=t>=0&&t<6.2
    if(!root.visible)return
    const grow=1-Math.exp(-7*t)
    smoke.scale.set(1.36,smash?.66:1.51,1.52).multiplyScalar(.1+grow*.6+t*.26)
    smoke.position.set(1.4*t,fire?3.48*t:smash?.29*t:.77*t,0);smoke.rotation.y=t*.21
    ash(t,(fire?.45:smash?.37:1)*ss(t,.02,.38)*(1-ss(t,2.7,6.1)))
    if(fire){
      cloud.scale.setScalar(.15+grow*(1.23+.16*Math.sin(14*t)))
      cloud.position.set(t*.76,t*3.6,0);cloud.rotation.z=Math.sin(t*3)*.21
      glow(t,(.08+.29*(1-ss(t,.01,.34)))*(1-ss(t,.72,1.87)))
    }
    if(sparks)sparks.visible=t<(fire?2.5:1.07)
    stone.visible=t<3.4
    if(!stone.visible)return
    for(let i=0;i<n;i++){
      const [vx,vy,vz,w,x,z]=vel[i]
      temp.position.set(x+t*vx,t*(vy-9.7*t),z+t*vz)
      temp.rotation.set(i*3+t*x,vy*t*.25,z*t)
      temp.scale.set(w,w*.63,w*(i%14?1.31:4.7))
      temp.updateMatrix()
      stone.setMatrixAt(i,temp.matrix)
      if(sparks?.visible){
        const delay=(i%11)*.032,k=Math.max(0,t-delay),fade=1-ss(k,.27+(i%7)*.12,1.43+(i%8)*.105)
        temp.position.set(x+vx*k*1.54,k*(vy*1.32-12.4*k),z+vz*k*1.54)
        temp.lookAt(x+vx*(k+.04)*1.54,temp.position.y+.04*(vy*1.32-24.8*k),z+vz*(k+.04)*1.54)
        temp.scale.set(.026+.007*(i%5),.027,.37+.026*Math.hypot(vx,vz)).multiplyScalar(k?fade*(fire?1:.58*(1-ss(t,.52,1.07))):0)
        temp.updateMatrix();sparks.setMatrixAt(i,temp.matrix)
      }
    }
    stone.instanceMatrix.needsUpdate=true
    if(sparks?.visible)sparks.instanceMatrix.needsUpdate=true
  }}
}
export function makeEffects(scene,track,game){
  const events=game.events.map((e,i)=>{
    if(e.s===3110)return ()=>{}
    const updateFire=i<2?bridgeFire(scene,track,e):null
    const layers=Array.from({length:i<2?3:2},(_,j)=>{
      const b=burst(scene,189+i*145+j,i<2,i>=3)
      track.pose(b.root,e.s+3+12*j,e.side*(6+j%2*2),0)
      return b
    })
    return ()=>{
      updateFire?.()
      layers.forEach((layer,j)=>layer.step(e.age-j*.23))
    }
  })
  const collapse=endCollapse(scene,track,game)
  const green=new T.Color(.13,8,1.64),red=new T.Color(8,.19,.045)
  const lamps=Array.from({length:5},(_,i)=>{
    const light=new T.Mesh(new T.SphereGeometry(.393,18,10),new T.MeshBasicMaterial())
    light.scale.z=.27;light.position.set(-1.09+(i-2)*.883,14.61,-53.02)
    scene.add(light)
    return light
  })
  const show=[]
  const radiator=new SplatBuilder(),grit=new SplatBuilder(),roadMist=group(scene),tireHaze=group(scene)
  const rng=randomStream(3895)
  track.pose(roadMist,2394,0,-8.9)
  for(const side of [-1,1]){
    for(let i=0;i<86;i++){
      const u=rng(),radius=.08+.32*u
      grit.add(side*(7.4+3.5*rng()),.33+rng()*.75,1.4+rng()*3,
        radius*1.6,radius,radius*1.8,[u,u,0],.18,.172,.143,.11)
      radiator.add(side*(.76+.6*rng()*u),.17+u*rng()*.47,1.62+u*3.1,
        radius,radius*.61,radius*1.5,[0,side*u,0],.31,.34,.38,.14)
    }
    for(const x of [6,8,10])
      grit.add(x*side,2.05,1.41,.76,.099,.42,[0,0,0],4,.32,.034,.6)
  }
  const dust=grit.finish(roadMist),skid=radiator.finish(tireHaze)
  const tail=game.player
  show.push(()=>{
    const t=game.elapsed
    const truck=game.trucks.find(o=>o.active&&Math.abs(tail.s-o.s)<148)
    roadMist.visible=!!truck
    if(truck)track.pose(roadMist,truck.s,truck.x,-8.9)
    if(roadMist.visible)dust(t,.65+.33*Math.sin(t*14))
    track.pose(tireHaze,tail.s,tail.x,tail.y)
    tireHaze.rotation.x=tail.tilt
    const spin=ss(tail.zSpeed,8,30)*(!tail.air&&!game.fall?1:0)
    skid(t,ss(tail.s,2600,3020)*spin*(.5*tail.brake+1.4*Math.abs(tail.slip)+.08*tail.boost))
  })
  {
    const s=53
    const n=326,temp=new T.Object3D(),ran=randomStream(s)
    const flares=new T.InstancedMesh(new T.OctahedronGeometry(),new T.MeshBasicMaterial(),n)
    flares.frustumCulled=false
    const sprays=Array.from({length:n},(_,i)=>{
      flares.setColorAt(i,i%3===0?new T.Color(5,6,4):green)
      return [i%2?-1:1,ran()*13,ran()*20+12,ran()*12-6,ran()*.7]
    })
    track.pose(flares,s);scene.add(flares)
    show.push(()=>{
      const t=game.elapsed
      flares.visible=t>0&&t<3.6
      if(!flares.visible)return
      sprays.forEach(([sign,v,h,z,d],i)=>{
        const k=Math.max(0,t-d)
        temp.position.set(sign*(13.43-v*k),1.7+k*(h-10.4*k),z*k)
        temp.rotation.set(z,0,sign*Math.atan2(v,h-20.8*k))
        temp.scale.set(.049,k?.32:0,.049);temp.updateMatrix()
        flares.setMatrixAt(i,temp.matrix)
      })
      flares.instanceMatrix.needsUpdate=true
    })
  }
  return ()=>{
    collapse(game.player.s)
    for(const step of events)step()
    for(const step of show)step()
    lamps.forEach((m,i)=>{
      m.visible=i<game.lights
      m.material.color.copy(game.go?green:red)
    })
  }
}
