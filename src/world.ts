import { badge } from './pickups'
import { riderLayer } from './rider'
import * as T from 'three'
import { createFocus } from './focus'
import { chase } from './chase'
import { cabCamera, launchCamera, introSeconds } from './opening'
import { createGate } from './gate'
import { createStreet } from './street'
import { createHorde } from './horde'
import { spacing, trailLength, type Effect, type Run } from './game'

const up = new T.Vector3(0,1,0)
const reduced = matchMedia('(prefers-reduced-motion:reduce)').matches

// Pooled hit sparks, tracers and contact particles. Shared geometry persists across runs.
function makeEffects(scene:T.Scene) {
  const particles = new T.InstancedMesh(new T.SphereGeometry(1,5,4),new T.MeshBasicMaterial({fog:false}),200)
  particles.count = 0
  particles.frustumCulled = false
  particles.renderOrder = 5
  scene.add(particles)
  const temp = new T.Object3D()
  const direction = new T.Vector3()
  const gold = new T.Color(0xffea88), charge = new T.Color(0x81faff)
  const special = {
    blast: {hot:0xff731f, light:0xffda63, radius:.24, speed:9, size:.075},
    frost: {hot:0x36c7ff, light:0xd4f9ff, radius:.16, speed:4, size:.067},
    mark:  {hot:0xad59ff, light:0xf8aaff, radius:.10, speed:3, size:.059},
  }
  const pool = Array.from({length:particles.instanceMatrix.count},()=>({
    pos:new T.Vector3(),v:new T.Vector3(),color:new T.Color(),life:0,size:0,ray:false,
  }))
  let cursor = 0
  const next = () => pool[cursor++%pool.length]
  function add(event: Effect, start:T.Vector3, enhanced:boolean) {
    if (event.type!=='hit' && event.type!=='gateHit') return
    const gate=event.type==='gateHit'
    const mod=!gate && event.mod ? special[event.mod] : undefined
    const {x,y,z} = event
    if (gate || event.first) {
      const p=next()
      p.pos.set(x,y,z)
      p.v.copy(p.pos).sub(start)
      p.pos.lerp(start,.49)
      p.size = gate?.014:enhanced?.018:.011
      p.life = .043
      p.ray = true
      if(mod)p.color.set(mod.light)
      else p.color.copy((gate?event.value>0:enhanced)?charge:gold)
    }
    const count=gate?(event.flipped?30:6):mod?(event.kill?14:event.first?8:5):(event.kill?20:7)
    for(let i=0;i<count;i++){
      const p=next()
      p.ray=false
      p.pos.set(x,y,z+.19)
      if(mod){
        // A short fan of shards per impact, including secondary targets.
        // The same instanced pool bounds the cost even on crowded waves.
        const a=i*2.4
        const dx=Math.cos(a),dy=Math.sin(a)
        p.pos.x+=dx*mod.radius
        p.pos.y+=dy*mod.radius
        p.v.set(dx*mod.speed,dy*mod.speed+1.5,Math.random()*4)
        p.color.set(i%2?mod.light:mod.hot)
        p.life=.14+Math.random()*.13
        p.size=mod.size
        continue
      }
      p.v.set((Math.random()-.5)*7,Math.random()*5,(Math.random()-.2)*5)
      p.color.set(gate?(i%2?0xfafaff:event.value>0?0x21e7ff:0xff9621):i%2?0xb9ff45:0x56d828)
      p.life=.14+Math.random()*.24
      p.size=.035+Math.random()*.055
    }
  }
  function update(dt:number) {
    let count=0
    for(const p of pool) {
      if(p.life<=0) continue
      if(!p.ray){
        p.v.y-=dt*15
        p.pos.addScaledVector(p.v,dt)
      }
      const size=p.size*Math.min(1,p.life*20)
      temp.position.copy(p.pos)
      temp.quaternion.setFromUnitVectors(up, direction.copy(p.v).normalize())
      temp.scale.set(size,p.ray?p.v.length()*.49:1.8*size,size)
      temp.updateMatrix()
      particles.setMatrixAt(count,temp.matrix)
      particles.setColorAt(count++,p.color)
      p.life-=dt
    }
    particles.count=count
    particles.instanceMatrix.needsUpdate=true
    if(particles.instanceColor) particles.instanceColor.needsUpdate=true
  }
  function clear() { for(const p of pool) p.life=0 }
  return {add,update,clear}
}

function trackFX(scene:T.Scene, pickupX:(r:Run,lane:number)=>number) {
  const geo = new T.PlaneGeometry(2.32,32).rotateX(-Math.PI/2)
  const mark = new T.Mesh(geo,new T.MeshBasicMaterial({transparent:true,depthWrite:false,fog:false}))
  const danger = mark.clone()
  danger.material = mark.material.clone()
  scene.add(mark,danger)
  const ring = new T.Mesh(new T.RingGeometry(.65,.7,48).rotateX(-Math.PI/2), mark.material.clone())
  scene.add(ring)
  const badges={coin:badge("coin"),heal:badge("heal"),shield:badge("shield")}
  const pickups = Array.from({length:trailLength},()=>{
    const base = ring.clone()
    base.material = ring.material.clone()
    const sprite=new T.Sprite(badges.coin.clone())
    scene.add(base,sprite)
    return {base,sprite}
  })
  return (r: Run | undefined) => {
    mark.visible=!!r && r.phase!=='cruise'
    ring.visible=!!r
    danger.visible=!!r?.warning
    const future=r?.upcomingGifts()
    pickups.forEach(({base:p,sprite},i)=>{
      const g=r?.gifts[i]??(future && {lane:future.lane,z:future.z-4.5*i,kind:i===2?future.middle:'coin' as const})
      sprite.visible=p.visible=!!g
      if (!g || !r) return
      p.position.set(pickupX(r,g.lane),.055,g.z)
      sprite.material.map=badges[g.kind].map
      p.material.opacity=sprite.material.opacity=future?.fade??1
      const phase=r.time*4+g.z*.24
      sprite.position.set(p.position.x,1.16+.08*Math.sin(phase),g.z)
      const size=Math.min(1.25,.48-.024*g.z)
      sprite.scale.set(size*(g.kind==='coin'?.85+.15*Math.cos(phase*2):1),size,1)
      p.scale.setScalar(.62)
      p.material.color.set(g.kind==='coin'?0xffd83e:g.kind==='heal'?0x51ffa1:0x43edff)
    })
    if (!r) return
    const guide=!r.boss && r.lane!==r.targetLane && r.lane!==r.fork?.lane
    mark.position.set((guide?r.targetLane:r.lane)*spacing,.035,-17)
    mark.material.color.set(r.phase==='supply'?0xffc94a:0x53f6ff)
    mark.material.opacity=guide?.12:r.shield?.046:.012
    const target=r.enemies.filter(e=>e.hp>0&&e.lane===r.lane&&e.z>=-26).sort((a,b)=>b.z-a.z)[0]
    ring.visible=!!target
    if(target){
      ring.position.set(target.x,.06,target.z)
      ring.scale.setScalar(target.boss?1.68:1)
      ring.material.color.set(0xffe74b)
    }
    if(r.warning) {
      danger.position.set(r.warning.lane*spacing,.043,-14)
      danger.material.color.set(0xff102f)
      danger.material.opacity=.34+.18*Math.sin(r.time*16)
    }
  }
}

export async function createWorld(canvas:HTMLCanvasElement,id:string) {
  const renderer = new T.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'high-performance'})
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  const scene = new T.Scene()
  const cam = new T.PerspectiveCamera(42,1,.1,600)
  const rider = riderLayer(scene,renderer)
  const [street,horde] = await Promise.all([createStreet(scene),createHorde(scene),rider.select(id)])
  const {truck} = street
  const focus = createFocus(renderer)
  const fx = makeEffects(scene)
  const gate = createGate(scene)
  const pickupX = (r:Run,lane:number)=>r.pickupX(lane,cam.aspect<1)
  const tracks = trackFX(scene,pickupX)
  function resize(){
    const w = canvas.clientWidth, h = canvas.clientHeight
    cam.aspect = w/h
    renderer.setPixelRatio(Math.min(devicePixelRatio,2, Math.sqrt(2150000/(w*h))))
    renderer.setSize(w,h,false)
    cam.updateProjectionMatrix()
  }
  resize()
  new ResizeObserver(resize).observe(canvas)
  const projection = new T.Vector3()
  function project(x:number,y:number,z:number) {
    const p=projection.set(x,y,z).project(cam)
    return [(p.x+1)*50,(1-p.y)*50]
  }

  let clock=0
  function frame(dt:number,r?:Run,opening?:number | 'cab') {
    if(!r && !reduced) clock+=dt
    const launching=typeof opening==='number'
    const time=launching?opening-introSeconds:r?.time??clock
    const last=r?.sinceShot??10
    street.update(launching?time*(6.35-time*.8):r?.distance??clock*(opening==='cab'?5:1.65))
    const rig=launching?launchCamera(cam,truck,opening):chase(cam,truck,time,r)
    const muzzle=rider.sync(rig,time,last,1/(r?.frequency??6),launching?0:r?.settled??10)
    if(opening==='cab'){
      cabCamera(cam)
      muzzle.set(-2.5,1.5,-17)
    }
    if(r) for(const e of r.events) fx.add(e,muzzle,!!(r.gatePower||r.gateRate))
    else fx.clear()
    fx.update(dt)
    tracks(r)
    gate(r,cam,dt)
    horde.update(r?.enemies??[],time,cam,r?.incoming)
    if(r?.gate){
      const target=r.fork?.lane===r.lane?r.fork:r.gate
      muzzle.set(target.lane*spacing,1.7,target.z)
    }
    focus(scene,cam,muzzle)
  }
  return {frame,project,select:rider.select,setChapter:street.setChapter}
}
export type World = Awaited<ReturnType<typeof createWorld>>
