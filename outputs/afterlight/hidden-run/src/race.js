import * as T from 'three'
import {makeHidden} from './hidden-run.js'
import {sample} from './sample.js'
import {sideGirder} from './race-girder.js'
import {bridgeLighting,stableSun} from './bridge-light.js'
import {createTrack} from './race-path.js'
import {makeRoad} from './race-road.js'
import {coinVisuals} from './race-mint.js'
import {makeSession} from './race-session.js'
import {buildBeasts} from './race-beasts.js'
import {buildDistricts} from './race-districts.js'
import {entryCamera,entryDoor} from './race-cockpit.js'
import {makeVehicle} from './race-vehicles.js'
import {transit} from './race-transit.js'
import {buildWorks} from './race-works.js'
import {makeEffects} from './race-effects.js'
import {carImpact} from './race-crash.js'
import {raceUI} from './race-ui.js'
import {roadGrit} from './race-roadgrit.js'
import {ironwork} from './race-ironwork.js'

const {clamp,lerp,smoothstep:ss,damp}=T.MathUtils
const V=()=>new T.Vector3()
export function createRace(city,sound,keys,van){
  const scene=city.scene,world=new T.Group(),fleet=new T.Group(),track=createTrack()
  const sun=new T.DirectionalLight(0xffd1a3,3.3),sky=new T.HemisphereLight(0xd6e6ff,0xb1a399,1.68)
  sun.position.set(34,22,-100)
  scene.add(sun.target)
  sun.castShadow=true
  Object.assign(sun.shadow.camera,{left:-46,right:46,top:46,bottom:-46,near:.35,far:230})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(1536,1536);sun.shadow.bias=-.00044;sun.shadow.normalBias=.038;sun.shadow.radius=2.3
  if(sample){
    sun.shadow.mapSize.set(2048,2048)
    Object.assign(sun.shadow.camera,{left:-37,right:37,top:37,bottom:-37})
    sun.shadow.camera.updateProjectionMatrix()
    sun.shadow.normalBias=.022;sun.shadow.bias=-.000086
  }
  scene.fog=new T.FogExp2(0xb4aca4,.00159)
  scene.add(world,fleet,sun,sky)
  const g=makeSession(track,sound.cue),p=g.player,steel=ironwork(world,track)
  const road=makeRoad(world,track),districts=buildDistricts(world,track),beasts=buildBeasts(world,track)
  const effects=makeEffects(world,track,g),crash=carImpact(world,track,g),coins=coinVisuals(world,g)
  const grit=roadGrit(world,track,g),roadTraffic=transit(world,track,g),works=buildWorks(world,track,g,road)
  const chase=new T.Vector3(),aimDir=new T.Vector3()
  const lightTarget=V(),sunDirection=V().set(34,22,-100)
  const flare=new T.PointLight(0xff8029,0,68,1.56)
  world.add(flare)
  if(sample)sideGirder(world,track)
  world.traverse(m=>{
    if(m.isMesh&&!m.material.transparent&&!m.material.isShaderMaterial&&!m.material.isMeshBasicMaterial){
      m.receiveShadow=true
      if(!m.isInstancedMesh||m.count<1500)m.castShadow=true
    }
  })
  const cars=g.field.map(c=>{
    const a=makeVehicle(c.kind,c.id+1)
    fleet.add(a)
    a.traverse(m=>{if(m.isMesh&&!m.material.transparent)m.castShadow=m.receiveShadow=true})
    const truck=c.kind==='truck',bike=c.kind==='bike'
    city.blockers.push([c.lane,3-c.grid,truck?1.93:bike?.76:1.33,truck?3.52:bike?1.5:2.64])
    a.userData.contact=a.getObjectByName('Tire contact patches')
    return a
  })
  const hidden=makeHidden(g,keys,sound,cars[0],fleet,van)
  const lightHero=sample?bridgeLighting(city,track,fleet,sun,steel):null
  const entryPos=V(),entryRotation=new T.Quaternion(),look=V(),eye=V()
  const drive={s:0,go:false},ui=raceUI(g,track,keys)
  const riverFog=new T.Color(0x677483),streetFog=new T.Color(0xb4aca4)
  let near=false,dist=0,entryFov=64,followYaw=0,followV=0,plane=0
  // The player can look around the actual car with a drag or the right stick.
  // This camera offset never feeds back into the tyre or steering controls.
  let drag=false,azimuth=0,elevation=0,orbit=0
  let recenter=null
  function home(){drag=false;azimuth=elevation=orbit=0;recenter=null}
  function pan(dx,dy){
    if(hidden.active){hidden.pan(dx,dy);return}
    if(g.stage!=='lights'&&g.stage!=='race')return
    drag=true
    azimuth+=dx*2.42
    elevation=clamp(elevation+dy*1.14,-.38,1.02)
  }
  function reset(){
    hidden.reset();home()
    city.crownGlow.value=0;g.reset();followYaw=0;followV=plane=0;near=false;dist=13
    world.visible=fleet.visible=false
    sun.intensity=2.65;sky.intensity=1.72;scene.fog.density=.00165
    sound.motor(null)
    ui.reset()
  }
  function board(cam){
    if(!near||g.stage!=='walk')return
    if(document.pointerLockElement)document.exitPointerLock()
    entryPos.copy(cam.position);entryRotation.copy(cam.quaternion);entryFov=cam.fov
    near=false;g.board()
  }
  function vehicles(t){
    const door=entryDoor(g.entry)
    cars[0].userData.damage.value=g.blockAge
    for(let i=0;i<cars.length;i++){
      const car=cars[i],c=g.field[i],gap=c.s-p.s
      const age=i?c.out:g.blockAge
      if(car.userData.vapor)car.userData.vapor.value=ss(age,.085,.49)
      car.visible=!i?age<.49:age<.49&&gap<344&&(orbit>.03&&gap>-245||gap>-38&&!(gap<-3&&Math.abs(c.x-p.x)<2.12&&gap>-12))
      if(!car.visible)continue
      car.position.copy(c.position)
      car.quaternion.copy(c.rotation)
      if(c.kind==='bike')car.rotateZ(-c.steer*1.65)
      car.userData.contact.visible=!!c.contacts&&!c.out&&(!g.blockAge||i!==0)
      car.userData.struts.copy(c.suspension)
      car.userData.turns.copy(c.wheels)
      car.userData.drive(c.s,c.steer,c.brake,c.boost,i?0:door,t,i?0:g.entry,c.speed,c.rpm)
    }
  }
  function camera(cam,dt){
    const speed=Math.abs(p.zSpeed),s=p.s,t=g.time
    const zoom=ss(speed,4,73),surge=p.boost
    const shake=g.shock*.141+.005*zoom
    followV=damp(followV,zoom,4,dt)
    plane=damp(plane,clamp(p.tilt,-.32,.34),5.4,dt)
    // Follow the car's yaw and pitch. The track tangent is never the view vector.
    const diff=p.heading-followYaw
    followYaw+=Math.atan2(Math.sin(diff),Math.cos(diff))*(1-Math.exp(-dt*10.5))
    chase.set(Math.sin(followYaw),0,-Math.cos(followYaw))
    aimDir.copy(chase)
    if(speed>4&&p.zSpeed>0)aimDir.lerp(p.forward,.45).setY(0).normalize()
    const monster=ss(s,4030,4110)
    const squeeze=p.level*(ss(s,2111,2150)*(1-ss(s,2183,2210))+ss(s,2327,2374)*(1-ss(s,2406,2457)))
    const reveal=ss(s,3798,3847)*(1-ss(s,3924,4010))
    const lunge=ss(s,3688,3768)*(1-ss(s,3797,3842))
    const ending=ss(s,5280,5360),halt=ss(g.blockAge,0,1.7)
    const behind=7.34+.67*followV+surge*.24-.95*squeeze+ending*1.67+halt*3.68
    const ref=p.position
    eye.copy(ref).addScaledVector(chase,-behind)
    eye.y+=2.81+.19*followV-1.29*squeeze-clamp(plane,-.22,.23)*behind*.82+halt*1.82
    look.copy(ref).addScaledVector(aimDir,10.1)
    look.y+=.57+plane*6.7+.34*squeeze+monster*1.42+lunge*2.9+reveal*4.62+ending*2.43+halt*.9
    if(g.impactPosition){
      // Keep the camera over the break while momentum carries the wreck away.
      // Follow its initial plunge with a downward pan, never through the road.
      const impact=g.impactPosition,fall=Math.max(0,impact.y-ref.y)
      const drag=1-Math.exp(-g.blockAge*3.7)
      eye.x+=(impact.x-ref.x)*drag
      eye.z+=(impact.z-ref.z)*drag
      eye.y+=fall
      look.x+=(impact.x-ref.x)*drag*.92
      look.z+=(impact.z-ref.z)*drag*.92
      look.y+=fall-Math.min(9,fall*.6)
    }
    const rx=g.pad?.axes?.[2]||0,ry=g.pad?.axes?.[3]||0
    const stick=!drag&&Math.hypot(rx,ry)>.2
    const active=(drag||stick)&&(g.stage==='lights'||g.stage==='race')
    if(active&&stick){
      azimuth+=dt*rx*3.65
      elevation=clamp(elevation+dt*ry*1.62,-.38,1.02)
    }
    if(active){
      recenter=null
      orbit=damp(orbit,1,10.6,dt)
    }else if(orbit>0){
      if(!recenter){
        const yaw=Math.atan2(Math.sin(azimuth),Math.cos(azimuth))
        recenter={yaw,pitch:elevation,weight:orbit,age:0,duration:.42+.151*Math.abs(yaw)}
      }
      const r=recenter
      r.age+=dt
      const u=r.age/r.duration
      azimuth=r.yaw*(1-ss(u,0,.84))
      elevation=r.pitch*(1-ss(u,0,.93))
      orbit=r.weight*(1-ss(u,.13,1))
    }
    if(orbit>.001){
      const a=followYaw+azimuth,r=lerp(behind,4.98+1.27*followV,orbit)
      const h=lerp(Math.atan2(eye.y-ref.y-.85,behind),.19+elevation,orbit)
      eye.set(ref.x-r*Math.sin(a)*Math.cos(h),ref.y+.85+r*Math.sin(h),ref.z+r*Math.cos(a)*Math.cos(h))
      // Keep the car centred during the arc. Extend the look-ahead only
      // as the lens is back above the rear axle.
      const focus=Math.max(orbit,ss(Math.abs(azimuth),.015,.39))
      look.lerp(aimDir.copy(ref).setY(ref.y+.76),focus)
      g.engine.clearView(aimDir.copy(ref).addScaledVector(p.up,1.06),eye,p.chassis)
    }else if(g.go&&p.contacts>0)g.engine.clearView(aimDir.copy(ref).addScaledVector(p.up,1.37),eye)
    // The last intact ties are the camera's physical limit. See the vehicle
    // fall into the opening without driving the lens through the creature.
    if(g.finalStrike&&s>5348){
      const edge=ss(s,5348,5369)
      eye.lerp(track.at(5353-halt*6,-1.5+halt*6,5.2+halt*4,aimDir),edge)
      look.lerp(track.at(5376,0,5.65+halt*2.3,aimDir),edge)
    }
    eye.x+=shake*Math.sin(74*t);eye.y+=shake*Math.cos(52*t)
    cam.position.copy(eye);cam.lookAt(look)
    cam.rotateZ(-clamp(p.spin,-.1,.1)*.18+Math.sin(71*t)*shake*.18)
    cam.fov=54+followV*9.8+surge*3.2+monster*6+ending*6+reveal*3+lunge*5
    if(g.go&&s<-.35&&Math.abs(p.x-1.75)<4.25&&!active){
      // Track the outer wheel through the turn. Both worlds use this same
      // camera in car-local coordinates on the transfer frame.
      const k=ss(-s,.35,9.25),angle=2.14*k,r=lerp(7.34,1.78,k)
      eye.set(-Math.sin(angle)*r,lerp(2.81,.426,k),Math.cos(angle)*r).applyQuaternion(p.rotation).add(ref)
      look.set(-.803*k,.57-.19*k,lerp(-10.1,-1.304,k)).applyQuaternion(p.rotation).add(ref)
      cam.position.copy(eye);cam.lookAt(look);cam.fov=54+6*k
    }
    if(g.entry<4.8)entryCamera(cars[0],cam,entryPos,entryRotation,entryFov,g.entry)
    cam.near=g.entry<4.8?.018:.072;cam.far=6600;cam.updateProjectionMatrix();cam.updateMatrixWorld()
  }
  function step(id,t,dt,cam,pre,fx,arriving){
    const active=id==='walk'||arriving
    world.visible=active;fleet.visible=active||t>=80.25
    if(!active){if(fleet.visible)vehicles(t);return}
    if(g.stage!=='walk'){
      if(!pre){
        g.pad=navigator.getGamepads?.()[0]??null
        if(!hidden.active)g.advance(dt,keys)
        const branch=hidden.step(dt,cam,fx)
        if(branch)return branch
      }
      camera(cam,dt)
      if(g.go)fx.chassis=cars[0]
      fx.motion=(.17+.22*ss(p.zSpeed,12,71)+p.boost*.14)*(1-ss(g.blockAge,0,.82))
      fx.exposure=.92+g.flash*.55
      fx.bloom=.07+p.boost*.034
      sound.motor(g.blockAge>.27?null:p)
    }else{
      const lateral=p.x-cam.position.x,longitudinal=cam.position.z-3
      dist=Math.hypot(lateral-1.39,longitudinal)
      near=lateral>=1.04&&lateral<2.92&&Math.abs(longitudinal)<2.17&&cam.position.y<9.1
    }
    drive.s=p.s;drive.go=g.go
    fx.dusk=!arriving
    fx.wide=arriving?0:g.stage==='walk'?ss(t,84.04,85.25):1-.48*ss(g.entry,3.4,4.78)+.24*followV
    if(g.go&&g.stage!=='eliminated'){
      cam.fov+=2.1*followV;cam.updateProjectionMatrix()
    }
    track.at(p.s+19,p.x,0,lightTarget)
    sun.target.position.copy(lightTarget);sun.position.copy(lightTarget).add(sunDirection)
    const event=g.events.find(e=>e.age>0&&e.age<2.4&&e.s<1600)
    flare.intensity=event?1400*(1-ss(event.age,.18,2.38))*(1+.19*Math.cos(event.age*25)):0
    if(event)track.at(event.s+14*event.age,event.side*6,4,flare.position)
    if(sample){
      stableSun(sun,lightTarget)
      fx.bindHero=renderer=>lightHero(renderer,p)
      fx.bridgeReflections=p.s<625
    }
    const tunnel=ss(-p.y,2,7)*(sample?ss(p.s,600,720):1)
    const alley=ss(p.s,3300,3550)*(1-ss(p.s,3900,4050))
    sun.intensity=3.37-2.61*tunnel-2.18*alley
    sky.intensity=1.74-.61*tunnel-.41*alley
    city.crownGlow.value=ss(p.s,3784,3847)*(1-ss(p.s,3946,4045))
    const shore=ss(p.s,1200,1870)
    scene.fog.color.copy(riverFog).lerp(streetFog,shore)
    scene.fog.density=.00096+.00043*shore+.00071*tunnel+.00039*alley-.00107*city.crownGlow.value
    road.wrecks.forEach((e,i)=>e.age=g.events[i].age)
    const s=p.s
    road.update(s,g.elapsed,g);roadTraffic();works(s,g.elapsed)
    steel(s,g.elapsed);beasts(s,g.elapsed,g)
    vehicles(t);effects();crash();coins();grit();districts(s,g.elapsed,g)
    if(g.facadeHit&&!pre){g.shock=Math.max(g.shock,.44);sound.cue('stomp',.63)}
    if(!pre&&!arriving)ui.update(cam,near,dist)
  }
  return {step,reset,board,drive,pan,prime:hidden.prime,release(){drag=false},
    get atDoor(){return near},
    get driving(){return g.stage!=='walk'},
    get eliminated(){return g.stage==='eliminated'},
    get complete(){return hidden.complete},
    restart(){hidden.reset();if(g.stage!=='walk'){home();g.startGrid();followYaw=plane=followV=0}},
    inspect(){return {lab:sample,keySun:sun.intensity,skyFill:sky.intensity,stage:g.stage,near,dist,s:p.s,x:p.x,y:p.y,dx:p.dx,v:p.zSpeed,entry:g.entry,air:p.air,
      elapsed:g.elapsed,go:g.go,lights:g.lights,rank:g.rank,hits:g.hits,branch:g.branch,position:p.position.toArray(),heading:p.heading,speed:p.speed,contacts:p.contacts,gear:p.gear,rpm:p.rpm,damage:p.damage,
      gold:g.gold,minted:g.minted,drops:g.mint.tokens.length,level:p.level,gate:p.gate?.s,jumps:[...g.completedJumps],transfers:g.transfers,blockAge:g.blockAge,detail:g.toaster,firstAI:g.field[1].s,ages:g.events.map(e=>e.age),...hidden.inspect()}}
  }
}
