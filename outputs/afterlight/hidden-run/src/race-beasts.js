import {empire,fracture} from './race-crown.js'
import {hide,joint,V,PI,ss,sin,cos,max,min,lerp} from './race-anatomy.js'
import {silverback} from './race-silverback.js'
import {theropod} from './race-theropod.js'
import {randomStream,SplatBuilder} from './gaussian.js'

const arc=f=>4*f*(1-f),ramp=(x,a,b)=>max(0,min(1,(x-a)/(b-a)))
// Three-dimensional soft contact occlusion under the approaching animal,
// expanding into hot concrete dust around a point on the broken carriageway.
function contact(root,track,seed){
  const ground=joint(root,'Contact'),cloud=joint(root,'Impact dust')
  const ao=new SplatBuilder(),dust=new SplatBuilder(),rnd=randomStream(seed)
  for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++){
    const a=Math.exp(-.31*(i*i+j*j))
    ao.add(i*1.48,.21,j*1.48,1.18,.089,1.25,[0,0,0],.004,.004,.007,.45*a)
  }
  for(let i=0;i<128;i++){
    const f=rnd(),a=rnd()*2*PI,r=1+.86*f,h=.3+rnd()*(1-f)*1.4
    const g=.042+rnd()*.1
    dust.add(r*sin(a),h,r*cos(a),.085+rnd()*.263,.17+h*.258,.09+rnd()*.2,[.33*cos(a),a,.56*sin(a)],
      g*1.12,g,g*.85,.065+.41*rnd())
  }
  const falloff=ao.finish(ground),scatter=dust.finish(cloud)
  return (t,s,x,height,after,anchor,target)=>{
    track.pose(ground,s,x,.024)
    ground.scale.setScalar(1+min(1,height*.065))
    falloff(t,.87*(1-ss(height,0,22)))
    track.pose(cloud,anchor,target)
    const k=anchor===3810?.62:1
    cloud.scale.set(1.2+.074*max(0,after),.46+k*1.77*ss(after,0,39),1.31+.079*max(0,after))
    cloud.position.y+=.2
    scatter(t,k*ss(after,-1.6,4)*(1-ss(after,4,67)))
  }
}

// The same animal walks from the tower into the foreground. Terrain is
// sampled under each landing, and fists stay fixed while the chest recoils.
function choreograph(ape,track,impact,spire){
  const {rig,update}=ape
  const scale=2.43,hand=V(),point=V()
  const down=9.06*scale,across=6.326*scale
  const sideReach=5.4+across+.079*down
  const leapTarget=track.at(4398,31,10)
  const aTower=spire.heading,aLanding=track.angle(4398)
  rig.scale.setScalar(scale)
  function crown(s,t){
    const vault=ramp(s,3938,4188),jump=arc(vault)
    const coil=ss(s,3895,3938)*(1-ss(s,3938,3970))
    const grip=1-ss(s,3918,3958)
    const swing=ss(s,3938,4146)
    const crouch=.16*grip+.66*coil+.78*ss(s,4172,4194)
    // Interpolate in world space rather than dragging the crown around
    // the right-hand railway bend. Shoulders rotate into the second roof.
    rig.position.copy(spire.landing).lerp(leapTarget,vault)
    rig.position.y+=jump*30
    rig.rotation.set(0,lerp(-aTower-.55,-aLanding-.29,swing),0,'YXZ')
    update(t,{side:1,jump,reach:grip,smash:.36*grip,crouch,run:0,phase:t*7,
      roar:jump*.79+.41*coil,lean:.28*grip,watch:.32+.12*coil,flight:vault,spire:grip,gaze:1})
  }
  function pursuit(s,t,game){
    // Leave a clean view of the park before he drops across the entire deck.
    const vault=ramp(s,5177,5320),arc1=arc(vault)
    const turn=ss(s,5182,5225),pivot=ss(s,5260,5314)
    const dive=ramp(s,5320,5348)
    const raise=ss(s,5309,5334),smash=ss(s,5335,5348)
    const blocked=game?.stage==='eliminated'
    const rage=ss(s,5324,5348)
    const breath=sin(t*3.52),roar=rage*(1.07-.3*ss(s,5348,5358)+.21*breath)
    const crouch=.68*(1-ss(vault,0,.127))+.7*ss(s,5333,5346)+.29*smash-.092*ss(s,5349,5364)+.027*breath*smash
    const station=lerp(5150+down,5397,vault)+(5369+down-5397)*dive
    const offset=lerp(sideReach,0,vault)+9*arc1
    const height=54*arc1+34*ss(s,5255,5316)*(1-dive*dive)
    const yaw=lerp(-.079,PI*.94,turn)+pivot*PI*1.06
    track.pose(rig,station,offset,height)
    rig.rotateY(yaw)
    if(smash){
      hand.set(0,0,9.06).multiplyScalar(scale).applyQuaternion(rig.quaternion)
      rig.position.lerp(track.at(5369,0,0,point).sub(hand),smash)
    }
    const target=game?.player?.x??0
    update(t,{side:1,jump:arc1,flight:vault,reach:raise,smash,crouch,run:0,phase:t*6,
      roar,lean:0,watch:.23+rage*.41,both:raise,gaze:0,
      hunt:smash*(.044*cos(t*2.61)+Math.atan2(target,blocked?20:34))})
    impact(t,lerp(station,5369,smash),lerp(offset,0,smash),height,s-5348,5369,0)
  }
  return (s,t,game,motion,reaction)=>{
    if(s<4200)return crown(s,t)
    if(s>=5177)return pursuit(s,t,game)
    const second=s>=4690,side=second?1:-1,anchor=second?5150:4340,hit=second?5094:4287
    const d=s-hit,lunge=ramp(d,-87,0),after=ss(d,54,83)
    let station=anchor+down,offset=side*sideReach,height=0,yaw=-side*.079,run=0,flight=0
    let jump=0,reach=ss(d,-61,-20)*(1-after),smash=ss(d,-23,0)*(1-after)
    let crouch=ss(d,-11,3)*(.658+.342*(1-ss(d,5,19)))*(1-after)
    let roar=ss(d,-52,-18)*(1-ss(d,49,73)),watch=.26+.21*smash,lean=smash,phase=t*7.2
    if(d<0 && (s<4341||s>=5007)){
      const from=second?[-23,5115,0]:[31,4398,10]
      offset=lerp(from[0],offset,lunge)
      station=lerp(from[1],station,lunge)
      height=from[2]*(1-lunge)+(second?19:24)*arc(lunge)
      jump=arc(lunge);flight=lunge
      yaw=lerp(side*.29,-side*.079,lunge)
      crouch=.78*(1-ss(lunge,0,.21))+ss(d,-11,3)
      roar=max(roar,jump*.73)
    }else if(s>=4341 && s<5007){
      const departure=ramp(s,4341,4465),cross=ramp(s,4525,4675),returning=ramp(s,4804,4952)
      const f=arc(departure),g=arc(cross),h=arc(returning)
      const turn=ss(s,4341,4386),approach=ss(s,4900,5007)
      station=lerp(4340+down,4564,departure)+108*ramp(s,4465,4525)+104*cross+153*ramp(s,4675,4804)
        +150*returning+36*ramp(s,4952,5007)
      offset=lerp(-sideReach,-25,departure)+52.5*cross-50.5*returning
      height=9*departure+6*cross-15*returning+28*f+25*g+23*h
      jump=f+g+h
      flight=departure<1?departure:cross<1?cross:returning
      yaw=lerp(.079,PI,turn)-.61*(g-h)-PI*approach+.29*approach
      run=ss(s,4368,4404)*(1-jump)*(1-ss(s,4952,5007))*motion
      phase=(station-4362)*.117
      height+=run*1.43*sin(phase)**2
      crouch=max(crouch,.78*ss(s,4972,5007),.68*(1-jump)*(1-run))
      roar=max(roar,jump*.7)
    }else if(second&&d>=54){
      crouch=max(crouch,.68*ss(d,54,83))
    }
    // Allow the bent rails to act as a launch ramp. Pull the knuckles
    // back from the strike point before either possible takeoff.
    const withdraw=ss(d,8,42)*(1-ss(d,64,83))
    const plant=ss(d,-22,0)*(1-ss(d,11,44))
    track.pose(rig,station,offset,height)
    rig.rotateY(lerp(yaw,-side*.079,plant))
    if(plant>0){
      hand.set(-side*6.326,0,9.06).multiplyScalar(scale).applyQuaternion(rig.quaternion)
      rig.position.lerp(track.at(anchor,5.4*side,0,point).sub(hand),plant)
    }
    const recoil=.71*withdraw
    const wristLift=4.38*withdraw*(1-jump)
    const gaze=lerp(-1,1,ss(s,4667,4717))
    const brace=run*ss(Math.abs(offset),12,22)*(.78+.16*sin(phase+.65))
    const wallSide=offset<0?1:-1
    update(t,{side,jump,reach,smash,crouch,run,phase,roar,lean,watch,flight,recoil,wristLift,gaze,
      brace,wallSide,reaction})
    impact(t,lerp(station,anchor,plant),lerp(offset,5.4*side,plant),height,d,anchor,5.4*side)
  }
}

// Sphere chains sample only the surfaces that can hurt a car. Each sample
// stays on the bone that drives its visible mesh, including the lower jaw.
// Buffer order is stable so physics can sweep the centres between updates.
function attachColliders(rex,ape){
  const claws=[],teeth=[],fists=[]
  function sample(pool,bone,kind,x,y,z,r){
    pool.push({bone,kind,local:V(x,y,z),r,pt:V()})
  }
  for(const bone of rex.toes){
    sample(claws,bone,'foot',0,.409,-.037,1.16)
    sample(claws,bone,'foot',0,.374,.62,1.02)
    for(const side of [-1,0,1]){
      sample(claws,bone,'foot',side*.651,.285,1.008,.605)
      sample(claws,bone,'foot',side*.826,.217,side?1.441:1.812,.441)
    }
  }
  for(const side of [-1,1]){
    for(const [z,w] of [[1.34,.65],[2.32,.595],[3.29,.531],[4.022,.447]]){
      sample(teeth,rex.lower,'jaw',side*w,-.673,z,.928)
      sample(teeth,rex.upper,'jaw',side*(w+.14),.053,z,.98)
    }
    sample(teeth,rex.lower,'jaw',side*.236,-.536,4.379,.639)
    sample(teeth,rex.upper,'jaw',side*.271,.019,4.512,.76)
  }
  for(const bone of ape.hands){
    sample(fists,bone,'fist',0,.142,0,3.36)
    for(const side of [-1,1])sample(fists,bone,'fist',side*.655,-.816,.916,2.27)
  }
  let bank=0
  const buffers=[[],[]]
  function append(contacts,pool){
    for(const {bone,local,pt,r,kind} of pool){
      pt.copy(local).applyMatrix4(bone.matrixWorld)
      const slot=contacts.length
      const item=buffers[bank][slot]??={x:0,y:0,z:0,kind,r}
      item.x=pt.x;item.y=pt.y;item.z=pt.z;item.kind=kind;item.r=r
      contacts.push(item)
    }
  }
  const chest=V(),body={x:0,y:0,z:0,r:12,scale:2.43,active:false}
  return (game,rexLive,biting,actor)=>{
    if(!game)return
    const contacts=game.beastContacts=[]
    game.rexBite=biting
    game.gorilla=null
    bank=1-bank
    if(rexLive){
      rex.rig.updateWorldMatrix(true,true)
      append(contacts,claws)
      if(biting)append(contacts,teeth)
    }
    if(actor<3938)return
    ape.rig.updateWorldMatrix(true,true)
    chest.set(0,4.93,.24).applyMatrix4(ape.chest.matrixWorld)
    body.x=chest.x;body.y=chest.y;body.z=chest.z
    body.active=actor>=4341&&actor<5007
    game.gorilla=body
    if(actor>=4250&&actor<4341 || actor>=5050&&actor<5177 || actor>=5320)
      append(contacts,fists)
  }
}

// Each leap starts as the racers approach its block. Once in the air the
// animal's clock carries it through to the next roof, even if the car brakes.
// Reversing the car cannot undo a strike or reverse a jump.
const beats=[3938,4200,4341,4489,4687,4794,5007,5177,5369]
function actionTime(actor,s,dt,velocity){
  let limit=0
  for(let i=0;i<beats.length-1;i++)if(s>=beats[i])limit=beats[i+1]
  const rate=max(38,min(68,velocity))
  return max(s,actor,min(limit,actor+dt*rate))
}

export function buildBeasts(scene,track){
  const {mat,clock}=hide(),alley=joint(scene,'Market ambush'),bridge=joint(scene,'Viaduct pursuit')
  const rex=theropod(alley,mat),bite=contact(alley,track,552)
  const crown=empire(scene,track),shatter=fracture(scene,track)
  const ape=silverback(bridge,mat),sync=attachColliders(rex,ape)
  const chase=choreograph(ape,track,contact(bridge,track,529),crown)
  const jaw=V(),origin=track.at(3810),up=V(0,1,0)
  let born=-1,last=-1,actor=0,reactionAt=-100,motion=0,aim=0,attack=-1
  rex.rig.scale.setScalar(1.79)
  alley.visible=bridge.visible=false
  return (s,t,game)=>{
    if(t<=0||t<last){
      born=-1;actor=0;last=-1;motion=0;reactionAt=-100;aim=0;attack=-1
      if(game)game.apeStrike=0
    }
    const dt=last<0?0:max(0,t-last)
    clock.value=last=t
    if(born<0&&s>=3660)born=t
    const age=born<0?-1:t-born
    crown.step(s,t);shatter(s,t,age)
    alley.visible=born>=0&&s>=3460&&s<4100
    bridge.visible=s>=3500
    let biting=false
    if(alley.visible){
      const emerge=ss(age,0,1.47)
      // Wind up, plant both feet, snap shut, hold the snout near the road,
      // release. Subsequent lunges alternate which hind foot bears the load.
      const period=2.53,index=max(0,Math.floor((age-1.22)/period))
      const u=age-1.22-index*period
      if(index!==attack&&u>=0){
        const lateral=game?.player?.x??0
        attack=index
        aim=index?max(-.209,min(.205,(lateral+.15)*.037)):.018
      }
      const d=u<.93?max(-75,(u-.93)*78):u<1.24?0:min(66,(u-1.24)*58)
      const strike=ss(d,-38,0)*(1-ss(d,10,43))
      const wind=ss(u,.08,.77)*(1-ss(u,1.32,2.12))
      const pace=(index%2?1:-1)*ss(u,.03,.298)*(1-ss(u,.302,.552))
      track.pose(rex.rig,3836.1-7.85*emerge,40.6-31.88*emerge)
      rex.rig.rotateY(-1.24+.715*ss(age,.41,1.51))
      rex.update(t,d,emerge,strike,aim*wind,pace)
      biting=d>=-29&&d<18
      jaw.set(0,-.66,4.024)
      rex.lower.localToWorld(jaw).sub(origin).applyAxisAngle(up,track.angle(3810))
      const after=(u-.886)*58
      bite(t,3810-jaw.z,jaw.x,max(0,jaw.y-.8),after,3810-jaw.z,jaw.x)
    }
    if(bridge.visible){
      const next=actionTime(actor,s,dt,game?.player?.zSpeed??55)
      const run=ss((next-actor)/max(.001,dt),.5,25)
      motion=lerp(motion,run,1-Math.exp(-dt*10))
      actor=next
      if(game?.facadeHit)reactionAt=t
      const lag=t-reactionAt,reaction=ss(lag,0,.055)*(1-ss(lag,.055,.344))
      chase(actor,t,game,motion,reaction)
      if(game)game.apeStrike=actor>=5348?5348:actor>=5094?5094:actor>=4287?4287:0
    }
    sync(game,alley.visible,biting,bridge.visible?actor:0)
  }
}

