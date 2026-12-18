import * as T from 'three'
import {kit,node} from './games-core.js'
import {randomStream,SplatBuilder} from './gaussian.js'

export function endCollapse(scene,track,g){
  const rand=randomStream(1405),slabs=[],root=track.pose(node(scene),5369)
  const rust=0x594133,iron=0x363538,trim=0xa59175
  for(let i=0;i<8;i++)for(const side of [-1,1]){
    const p=node(root,side*6.1,0,-i*6.38),k=kit(p)
    k.box(iron,0,-.56,-3.19,12.23,.98,6.41)
    for(let j=0;j<12;j++){
      k.box(rand()<.5?0x463e37:0x3c342e,0,-.02,-j*.535,12.23,.135,.436)
      for(const x of [-4.1,-1.78,1.48,4.26]){
        k.box(iron,x,.084,-j*.535,.24,.071,.27)
        k.cyl(trim,x,.136,-j*.535,.046,.076)
      }
    }
    for(const x of [-4.16,-1.69,1.41,4.01]){
      k.box(rust,x,.11,-3.19,.184,.16,6.39)
      k.box(trim,x,.208,-3.19,.14,.06,6.39)
      k.box(iron,x,-1.04,-3.19,.43,.55,6.39)
    }
    for(let j=0;j<4;j++){
      const x=5.74*side
      k.box(iron,x,.65,-j*1.61,.09,1.37,.106)
      k.beam(rust,[x,-1.5,-j*1.61],[x-side*3,-.91,-j*1.61],.141)
    }
    k.box(trim,side*5.74,1.28,-3.19,.124,.118,6.39)
    k.finish()
    slabs.push({p,x:side*6.1,z:-i*6.38,delay:Math.abs(i-1)*.034+.09*rand(),kick:1+rand(),side})
  }
  const splats=new SplatBuilder(),ash=node(root,0,.03,-6)
  for(let i=0;i<680;i++){
    const u=rand(),r=.17+1.32*u
    splats.add((rand()-.5)*22,rand()*2.64-1.04,-rand()*13,r,r*.79,r,[rand(),rand(),rand()],.24,.186,.146,.147+rand()*.28)
  }
  const dust=splats.finish(ash)
  const wreck=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshStandardMaterial({roughness:.78}),385)
  root.add(wreck);wreck.frustumCulled=false
  const bits=Array.from({length:wreck.count},(_,i)=>{
    wreck.setColorAt(i,new T.Color([rust,iron,trim,0x554338,0x281f1b][i%5]))
    return [rand()*24-12,rand()*17,rand()*22-11,rand()*21,rand()*17-7,rand()*.19+.067,rand()**3*5+.14]
  })
  const dummy=new T.Object3D()
  return s=>{
    root.visible=s>4700
    if(!root.visible)return
    const t=g.slamAge
    for(const {p,x,z,delay,kick,side} of slabs){
      const u=Math.max(0,t-delay)
      p.visible=u<3.7
      p.position.set(x+side*u*3,u*(kick*5-13*u),z-kick*u)
      p.rotation.set(-u*kick*1.2,u*.68,side*u*(1+kick))
    }
    wreck.visible=t>0&&t<3
    if(wreck.visible)bits.forEach(([x,z,v,h,d,w,l],i)=>{
      const u=Math.max(0,t-(i%8)*.031)
      dummy.position.set(x+v*u,h*u-12*u*u,-z-d*u)
      dummy.rotation.set(v*u,h*u,z*u)
      dummy.scale.set(w,.69*w,l);dummy.updateMatrix()
      wreck.setMatrixAt(i,dummy.matrix)
    })
    wreck.instanceMatrix.needsUpdate=wreck.visible
    ash.visible=t>0&&t<4.1
    if(ash.visible){
      ash.position.y=t*1.47;ash.scale.set(.62+.68*t,.58+1.15*t,.49+.67*t)
      dust(t,.87*(1-T.MathUtils.smoothstep(t,.34,3.36)))
    }
  }
}
