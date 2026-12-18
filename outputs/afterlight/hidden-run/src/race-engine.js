import R from '@dimforge/rapier3d-compat'
import * as T from 'three'
import {collisionWorld,roadMask,carGroup} from './race-colliders.js'
import {gates,deckHeight} from './race-decks.js'

let ready
export const initPhysics=()=>ready??=R.init()
const {clamp,damp}=T.MathUtils
const {abs,atan2,sin,cos,PI,min,max}=Math
export const physicsStep=1/90
const origin={x:0,y:0,z:0},vec=()=>new T.Vector3()
const gears=[0,3.17,2.19,1.62,1.28,1.057,.86]
const down={x:0,y:-1,z:0},axis={x:1,y:0,z:0}
const reasons={tram:'与电车相撞',sign:'撞上龙门架',beam:'撞上桥梁断面',truck:'撞上半挂车',ball:'遭摆锤撞击',barrier:'撞上重装路障',rail:'撞毁在护栏上',car:'车辆碰撞',pit:'坠入工地',deck:'车身严重受损',dent:'底盘受损',bridge:'坠入断桥'}
function vehicle(world,c,labels){
  const bike=c.kind==='bike',truck=c.kind==='truck'
  const radius=truck?.79:bike?.35:.358
  const half=bike?.29:truck?1.19:.83,axle=bike?.84:truck?1.69:1.308
  const mass=bike?386:truck?2970:c.id?1320:1368
  const height=truck?.96:.421
  const chassis=world.createRigidBody(R.RigidBodyDesc.dynamic().setCcdEnabled(!c.id)
    .setCanSleep(false).setAngularDamping(.79).setLinearDamping(.007))
  const hull=(w,h,l,y,f)=>{
    const r=world.createCollider(R.ColliderDesc.roundCuboid(w-.071,h-.071,l-.071,.071)
      .setTranslation(0,y,0).setMass(mass*f).setCollisionGroups(carGroup).setFriction(.29)
      .setRestitution(.128).setActiveEvents(R.ActiveEvents.COLLISION_EVENTS),chassis)
    labels.set(r.handle,'car')
    c.handles.push(r.handle)
  }
  c.handles=[]
  hull(bike?.37:truck?1.37:.954,truck?.55:.307,bike?1.14:truck?2.69:c.kind==='classic'?2.47:2.22,.019,.89)
  hull(bike?.32:truck?1.05:.736,truck?.7:.235,bike?.38:1.053,truck?1.08:.567,.11)
  const drive=world.createVehicleController(chassis)
  drive.indexUpAxis=1;drive.setIndexForwardAxis=2
  for(let i=0;i<4;i++){
    const wheel=truck||bike?radius:i<2?.343:.374
    const y=.3+wheel-height-.0533
    drive.addWheel({x:i%2?half:-half,y,z:i<2?-axle:axle},down,axis,.3,wheel)
    drive.setWheelSuspensionStiffness(i,46)
    drive.setWheelSuspensionCompression(i,5.2)
    drive.setWheelSuspensionRelaxation(i,6.06)
    drive.setWheelMaxSuspensionTravel(i,.178)
    drive.setWheelMaxSuspensionForce(i,mass*15.1)
    drive.setWheelSideFrictionStiffness(i,bike?1.46:1.27)
    drive.setWheelFrictionSlip(i,i<2?2.06:2.32)
  }
  Object.assign(c,{chassis,drive,height,mass,position:vec(),rotation:new T.Quaternion(),velocity:vec(),previous:vec(),
    forward:vec(),across:vec(),up:vec(),suspension:new T.Vector4(),wheels:new T.Vector4(),wheelBase:axle*2})
}
function tires(c,steering,load,braking,slide,turbo){
  const {drive,chassis,mass}=c,dt=physicsStep,v=abs(c.zSpeed)
  const reverse=load<0
  if(c.shift>0)c.shift-=dt
  const revs=v*gears[c.gear]*3.55*60/(2*PI*.36)
  if(c.shift<=0){
    if(revs>7140&&c.gear<6){c.gear++;c.shift=.125}
    else if(revs<3950&&c.gear>1){c.gear--;c.shift=.105}
  }
  c.rpm=damp(c.rpm,clamp(revs,930+abs(load)*1100,7900),17,dt)
  const torque=486*(1-.36*((c.rpm-4850)/3950)**2)*(.92+.31*c.boost)
  const tractive=torque*gears[c.gear]*3.55*.93/.359
  const force=load*tractive*(c.shift>0?.14:1)*(c.rpm>7700||reverse&&v>10?0:1)
  c.brake=slide?1:braking
  c.boost=damp(c.boost,turbo&&load>0?1:0,6,dt)
  c.throttle=load
  const target=steering*max(.045,.521/(1+.0085*v*v))
  c.steer=damp(c.steer,target,abs(steering)>.04?9.5:12.7,dt)
  const rr=abs(load)<.01&&v>.1?mass*(.14+.021*v):0
  for(let i=0;i<4;i++){
    const front=i<2
    const ack=front?atan2(Math.tan(c.steer),1-(i?.81:-.81)*Math.tan(c.steer)/c.wheelBase):0
    drive.setWheelSteering(i,-ack)
    drive.setWheelEngineForce(i,force*(front?.192:.308))
    drive.setWheelBrake(i,((slide&&!front?mass*5:braking*mass*(front?4.92:3.26))+.25*rr)*dt)
    if(!front)drive.setWheelFrictionSlip(i,slide?.71:2.32)
  }
  // Air resistance and downforce are real impulses; no pitch, yaw or lateral
  // position is imposed on the rigid body, even after takeoff or a collision.
  const drag=c.velocity.length()*(c.kind==='truck'?1.7:.54)*dt
  const wing=c.contacts>0?.72*v*v*dt:0
  chassis.applyImpulse({x:-drag*c.velocity.x-wing*c.up.x,y:-drag*c.velocity.y-wing*c.up.y,z:-drag*c.velocity.z-wing*c.up.z},true)
  if(c.air>.015&&c.zSpeed>6){
    // Pitching moment from the front splitter and staggered rear weight.
    // The angle of attack comes solely from relative air velocity.
    const attack=c.velocity.dot(c.up)
    const q=chassis.angvel()
    const omega=c.across.dot(q)
    const moment=(attack*1.13-omega*7.2)*dt*mass
    chassis.applyTorqueImpulse({x:c.across.x*moment,y:c.across.y*moment,z:c.across.z*moment},true)
  }
  drive.updateVehicle(dt,0,roadMask)
}
function telemetry(c,track){
  const {chassis,drive}=c
  c.rotation.copy(chassis.rotation())
  c.forward.set(0,0,-1).applyQuaternion(c.rotation)
  c.across.set(1,0,0).applyQuaternion(c.rotation)
  c.up.set(0,1,0).applyQuaternion(c.rotation)
  c.position.copy(chassis.translation()).addScaledVector(c.up,-c.height)
  c.velocity.copy(chassis.linvel())
  c.heading=atan2(c.forward.x,-c.forward.z)
  c.zSpeed=c.forward.dot(c.velocity)
  c.speed=Math.hypot(c.velocity.x,c.velocity.z)
  c.tilt=Math.asin(clamp(c.forward.y,-1,1))
  c.spin=atan2(c.across.y,c.up.y)
  c.slip=atan2(c.velocity.dot(c.across),max(3,abs(c.zSpeed)))
  track.project(c.position,c.s,c)
  const a=track.angle(c.s)
  c.dx=c.velocity.x*cos(a)+c.velocity.z*sin(a)
  c.contacts=0
  for(let i=0;i<4;i++){
    if(drive.wheelIsInContact(i))c.contacts++
    c.suspension.setComponent(i,.2467-drive.wheelSuspensionLength(i))
    c.wheels.setComponent(i,drive.wheelRotation(i))
  }
  c.air=c.contacts?0:c.air+physicsStep
  c.gate=gates.find(q=>c.s>=q.s&&c.s<q.end&&c.x>q.x)
  c.level=+(c.s>145&&c.s<1590&&(c.s<330||c.s>1470?c.x>0:c.y<-4.45)||c.s>1940&&c.s<2580&&(c.s>2480?c.x>0:c.y<-4.45))
}

export function driveEngine(track,g){
  const world=new R.World({x:0,y:-9.81,z:0})
  world.timestep=physicsStep
  world.maxCcdSubsteps=3
  const queue=new R.EventQueue(true)
  const {step:scenery,colliders}=collisionWorld(world,track,g)
  const map=new Map()
  for(const car of g.field){
    vehicle(world,car,colliders)
    for(const h of car.handles)map.set(h,car)
  }
  function place(c,s,x,level=0,speed=0,yaw=track.angle(s),height=deckHeight(s,level)){
    const pos=track.at(s,x,height+c.height+.016)
    const pitch=Math.atan2(track.height(s+1)-track.height(s-1),2)
    const q=new T.Quaternion().setFromEuler(new T.Euler(pitch,-yaw,0,'YXZ'))
    const b=c.chassis
    b.setEnabled(true);b.setTranslation(pos,true);b.setRotation(q,true)
    b.setLinvel({x:speed*sin(yaw),y:0,z:-speed*cos(yaw)},true);b.setAngvel(origin,true)
    b.resetForces(true);b.resetTorques(true)
    Object.assign(c,{s,flight:null,exitLane:null,gear:1,shift:0,rpm:930,steer:0,slip:0,air:0,lean:0,boost:0,out:0,stun:0,brake:1,
      inverted:0,damage:0,throttle:0,contact:null,crashReason:'',target:0})
    telemetry(c,track);c.air=0;c.suspension.set(0,0,0,0)
    c.wheelOrigin=c.wheels.clone();c.wheels.set(0,0,0,0)
  }
  function reset(){
    for(const c of g.field)place(c,c.grid,c.lane)
    scenery()
    queue.clear()
  }
  function advance(driver,hit,fail){
    scenery()
    for(const c of g.field){
      if(c.out){
        c.out+=physicsStep
        if(c.out>.49&&c.chassis.isEnabled())c.chassis.setEnabled(false)
        continue
      }
      c.previous.copy(c.velocity);c.contact=null
      const cmd=driver(c)
      tires(c,...cmd)
    }
    world.step(queue)
    queue.drainCollisionEvents((a,b,start)=>{
      if(!start)return
      const A=map.get(a),B=map.get(b)
      if(A)A.contact=colliders.get(b)
      if(B)B.contact=colliders.get(a)
    })
    for(const c of g.field){
      if(c.out>.49)continue
      telemetry(c,track);c.wheels.sub(c.wheelOrigin)
      if(c.out)continue
      const impact=Math.hypot(c.velocity.x-c.previous.x,c.velocity.z-c.previous.z,
        (c.velocity.y-c.previous.y)*(c.up.y>.79?.36:1))
      if(c.up.y<.18)c.inverted+=physicsStep
      else c.inverted=0
      const hard=c.contact&&['ball','barrier','truck','tram','sign','beam'].includes(c.contact)
      if(impact>2.6){
        c.damage+=max(0,impact-5.4)/28
        if(!c.id)hit(min(1,impact/13))
      }
      if(hard||impact>20||c.damage>=1)fail(c,reasons[c.contact]||'车辆损毁')
      else if(c.inverted>1.23)fail(c,'车辆翻覆')
      else if(g.finalStrike&&c.s>5369&&c.position.y<track.height(5369)-1.54&&!c.contacts)fail(c,'巨猩摧毁了轨道')
      else if(c.y< -14||abs(c.x)>track.width(c.s)+7||c.s>2610&&c.y< -4.6||c.s>1702&&c.s<1747&&c.position.y<10.4){
        fail(c,c.s>5345?'巨猩摧毁了轨道':c.s>3060&&c.s<3160?'坠入工地':'跌出赛道')
      }
    }
  }
  const sight=new R.Ray(origin,{x:0,y:0,z:-1})
  function clearView(target,eye,exclude){
    const l=eye.distanceTo(target)
    if(l<1)return
    sight.origin=target
    sight.dir={x:(eye.x-target.x)/l,y:(eye.y-target.y)/l,z:(eye.z-target.z)/l}
    const hit=world.castRay(sight,l,true,0,(8<<16)|(exclude?14:6),undefined,exclude)
    if(hit&&hit.timeOfImpact>.6)eye.lerp(target,clamp(1-(hit.timeOfImpact-.24)/l,0,1))
  }
  return {reset,advance,place,clearView,world,dispose(){queue.free();world.free()}}
}
