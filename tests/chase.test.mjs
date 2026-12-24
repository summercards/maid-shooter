import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { applyFrame } from '../src/chase.ts'
import { Rail } from '../src/rail.ts'
import { Run, spacing } from "../src/game.ts"
import refs from './projections.json' with {type:'json'}

const camera=new T.PerspectiveCamera(42,16/9,.1,600)
const truck=new T.Group(),rider=new T.Group()
function project(frame,from=frame,mix=1){
  const p=applyFrame(camera,truck,frame,undefined,from,mix)
  rider.position.set(p.x,p.y,p.z)
  rider.quaternion.copy(p.rotation)
  rider.scale.setScalar(p.scale)
  const probes=[[rider,0,0,0],[rider,0,0,1.6],[truck,.8,2,1.3],[truck,-.9,-1.9,.8]]
  return probes.flatMap(([obj,x,y,z])=>{
    const pt=obj.localToWorld(new T.Vector3(x,z,-y)).project(camera)
    return [(pt.x+1)/2,(pt.y+1)/2]
  })
}

test('The camera, mount and suspension match Blender projections at 1920×1080',()=>{
  for(const [f,row] of Object.entries(refs)){
    const points=project(+f)
    points.forEach((value,i)=>{
      const err=Math.abs(value-row[i])*(i%2?1080:1920)
      assert.ok(err<.01,'frame '+f+' projection error '+err+' pixels')
    })
  }
})

test('Turning, holding and reversing never splice a telephoto lens onto a close camera',()=>{
  for(const delay of [1,7,19,39,40,42,65,79,80,81,100,150]){
    const rail=new Rail()
    let u=-1,last
    for(let tick=0;tick<1800;tick++){
      const goal=[1,-1,0,1,-1,1,0,-1][Math.floor(tick/delay)%8]
      const before=u
      u+=T.MathUtils.clamp(goal-u,-.025,.025)
      rail.step(before,u,1/60)
      const [x,y,a,b]=project(rail.frame,rail.from,rail.mix)
      const size=Math.hypot((x-a)*16/9,y-b)
      assert.ok(size>.50 && size<.75)
      if(last)assert.ok(Math.abs(size-last)<.012)
      assert.equal(rider.scale.x,1.09)
      last=size
    }
  }
})

test('Right turn retains the stage depth and foot contact controls',()=>{
  const {contact,motion}=applyFrame(camera,truck,133)
  assert.equal(motion.index,7)
  assert.ok(motion.t>.95 && motion.t<1)
  assert.deepEqual(contact.map(n=>+n.toFixed(5)),[-.34069,.40515,-.05751,.04849,.99285,0])
})

test('Continuous left-to-right and return inputs reproduce opening Blender camera timing',()=>{
  const rail=new Rail()
  let u=-1
  for(let frame=1;frame<=160;frame++){
    const prior=u
    if(frame>38&&frame<=70)u+=1/16
    if(frame>124&&frame<=156)u-=1/16
    if(frame>1)rail.step(prior,u,1/24)
    assert.equal(rail.frame,frame)
    assert.equal(rail.mix,1)
  }
})

test('Portrait preserves Blender axes, foot contacts and suspension across all 335 poses',()=>{
  const phone=new T.PerspectiveCamera(42,9/20,.1,600), pickup=new T.Group()
  for(const aspect of [9/20,9/16,3/4]){
    phone.aspect=aspect
    for(let frame=1;frame<=335;frame++){
      const ref=applyFrame(camera,truck,frame,0)
      const p=applyFrame(phone,pickup,frame,0)
      assert.deepEqual(p,ref)
      assert.ok(camera.quaternion.equals(phone.quaternion))
      assert.ok(truck.position.equals(pickup.position) && truck.quaternion.equals(pickup.quaternion))
      const foot=new T.Vector3(p.x,p.y,p.z)
      const head=new T.Vector3(0,1.6*p.scale,0).applyQuaternion(p.rotation).add(foot)
      head.project(phone)
      foot.project(phone)
      const height=Math.hypot((head.x-foot.x)*aspect,head.y-foot.y)/2
      assert.ok(height>.42 && height<.49)
      const road=new T.Vector3(0,1,-30).project(phone)
      assert.ok(Math.abs(road.x)<.6 && road.y>head.y+.12 && road.y<.58)
      if([54,140,219,297].includes(frame)){
        assert.ok(Math.abs(foot.x)<.001 && Math.abs(foot.y+.84)<.001)
      }
      if(frame<=38||frame>=70&&frame<=124||frame>=156&&frame<=200||
          frame>=248&&frame<=281||frame>=313){
        assert.ok(foot.y < -1 && Math.abs(foot.x+.44*p.angle)<.001)
        const run=new Run(0,0,1)
        run.wave=p.angle===1?1:3
        const laneX=-p.angle*spacing
        for(const z of [-15,-33]){
          const coin=new T.Vector3(run.pickupX(0,true)-laneX,1.16,z).project(phone)
          assert.ok(Math.abs(coin.x)<.85 && coin.y>head.y)
        }
      }
    }
  }
})

test('Portrait steering and mid-turn reversals keep framing continuous at 60 Hz',()=>{
  const phone=new T.PerspectiveCamera(42,9/20,.1,600)
  for(const delay of [3,19,39,65,110]){
    const rail=new Rail()
    let u=-1,last
    for(let tick=0;tick<1800;tick++){
      const goal=[1,-1,0,1,-1,1,0,-1][Math.floor(tick/delay)%8]
      const before=u
      u+=T.MathUtils.clamp(goal-u,-.025,.025)
      rail.step(before,u,1/60)
      const p=applyFrame(phone,truck,rail.frame,0,rail.from,rail.mix)
      const foot=new T.Vector3(p.x,p.y,p.z)
      const head=new T.Vector3(0,1.6*p.scale,0).applyQuaternion(p.rotation).add(foot).project(phone)
      foot.project(phone)
      const height=Math.hypot((head.x-foot.x)*phone.aspect,head.y-foot.y)/2
      if(last){
        assert.ok(Math.abs(last.height-height)<.006)
        assert.ok(Math.abs(last.x-foot.x)<.02 && Math.abs(last.y-foot.y)<.015)
      }
      last={x:foot.x,y:foot.y,height}
    }
  }
})

test('Default landscape crop keeps the V109 left rider and truck in one projection',async()=>{
  const {default:source}=await import('./left.json',{with:{type:'json'}})
  for(const aspect of [16/9,946/468,20/9]){
    const lens=new T.PerspectiveCamera(42,aspect,.1,600)
    for(let i=0;i<source.length;i++){
      const time=(72-i)/24 // reverse leg at source frame 900+i
      const p=applyFrame(lens,truck,1,-spacing,1,1,{time,travel:-1})
      rider.position.set(p.x,p.y,p.z)
      rider.quaternion.copy(p.rotation)
      rider.scale.setScalar(p.scale)
      const ref=source[i]
      const probes=[[rider,0,0,0],[rider,0,1.6,0],[truck,.8,1.3,-2],[truck,-.9,.8,1.9]]
      const points=probes.map(([o,x,y,z])=>o.localToWorld(new T.Vector3(x,y,z)).project(lens))
      const height=points[1].y-points[0].y
      const scale=height/(ref[3]-ref[1])
      assert.ok(height/2>.76 && height/2<.82)
      for(let j=1;j<4;j++){
        const dx=(ref[j*2]-ref[0])*scale*(16/9)/aspect
        const dy=(ref[j*2+1]-ref[1])*scale
        assert.ok(Math.hypot(points[j].x-points[0].x-dx,points[j].y-points[0].y-dy)<.0001)
      }
      const target=new T.Vector3(-spacing,1,-35).project(lens)
      assert.ok(target.x>.33 && target.x<.85 && target.y>0)
      const gift=new T.Vector3(0,1.16,-33).project(lens)
      assert.ok(gift.x<.94)
    }
  }
})

test('Launch follows the turn and lands on the gameplay projection at zero distance',async()=>{
  const {launchCamera,introSeconds}=await import('../src/opening.ts')
  const {chase}=await import('../src/chase.ts')
  for(const aspect of [16/9,946/468,20/9,390/844]){
    const lens=new T.PerspectiveCamera(42,aspect,.1,600)
    const car=new T.Group()
    const views=new Set()
    let previous
    for(let i=0;i<=Math.round(introSeconds*60);i++){
      const pose=launchCamera(lens,car,i/60)
      views.add(pose.motion && Math.abs(pose.angle)<.1?1:pose.view)
      assert.ok(lens.projectionMatrix.elements.every(Number.isFinite))
      if(previous)assert.ok(previous.distanceTo(lens.position)*60<20,'Camera exceeded 20 m/s at frame '+i)
      previous=lens.position.clone()
      assert.equal(pose.scale,1.09)
    }
    assert.deepEqual([...views],[2,1,0])
    const sample=p=>[...lens.matrixWorld.elements,...lens.projectionMatrix.elements,...car.position,...car.quaternion,
      p.x,p.y,p.z,...p.rotation,...p.contact]
    const finish=sample(launchCamera(lens,car,introSeconds))
    const start=sample(chase(lens,car,0,new Run(0,0,1)))
    finish.forEach((v,i)=>assert.ok(Math.abs(v-start[i])<1e-5,'Camera / mount channel '+i+' on '+aspect))
  }
})
