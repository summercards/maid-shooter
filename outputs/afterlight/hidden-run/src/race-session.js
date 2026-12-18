import * as T from 'three'
import {mint} from './race-mint.js'
import {breaks} from './race-road.js'
import {gates,barriers,openAt} from './race-decks.js'
import {traffic,tickTraffic,jumps} from './race-rules.js'
import {driveEngine,physicsStep} from './race-engine.js'

const {clamp,smoothstep:ss}=T.MathUtils
const {sin,cos,max,min,abs,atan2}=Math
const hitPoint=new T.Vector3(),inverse=new T.Quaternion(),goal=new T.Vector3()
export function touchesBeast(c,balls){
  // Narrow-phase sphere vs oriented body. Empty space between limbs is open.
  inverse.copy(c.rotation).invert()
  for(const b of balls){
    const h=hitPoint.set(b.x,b.y,b.z).sub(c.position).applyQuaternion(inverse)
    const truck=c.kind==='truck',bike=c.kind==='bike'
    const dx=max(0,abs(h.x)-(truck?1.31:bike?.37:.951))
    const dz=max(0,abs(h.z)-(truck?2.7:bike?1.1:2.21))
    const height=truck?2.86:bike?1.58:abs(h.z)<1.15?1.29:.85
    const dy=max(0,h.y-height,.08-h.y)
    if(dx*dx+dy*dy+dz*dz<b.r*b.r)return b.kind
  }
  return null
}

// Only the competing drivers aim down the road. They have to steer, brake,
// regain grip and jump using the very same chassis controller as the player.
function opponent(track,g,c){
  if(g.elapsed<c.delay)return [0,0,1,false,false]
  const s=c.s,v=c.speed,id=c.id,look=clamp(9+.48*v,12,36),d=s+look
  let x=c.lane*.8,speed=c.vmax
  if(s<325)x=Math.sign(c.lane)*Math.min(11,abs(c.lane)+1)
  else if(s<1470){
    x=clamp(c.lane,-10.42,2.15)
    if(c.level){
      x=clamp(c.lane*.32,-3.6,2.1)
      const wall=barriers.find(b=>s>b.s-123&&s<b.s+2)
      if(wall)x=wall.x>4?-1.12:6.65
    }else if(s>686&&s<921)x=-3.17-id%3*3.27
    else if(s>=921&&s<=1290)x=s>1050?2.3+id%3*3.4:s<969?-2.4-id%3*2.1:1.32-id%3*2.84
  }
  if(s>1218&&s<1340&&!c.level){
    // Stay on the surviving half of the second breach, then use the open
    // lanes to the left of the next transfer. The outside lane is uphill.
    x=s<1250?2.17+id%3*2.94:s<1285?1.89+id%2*.93:2.05-id%3*3.22
    speed=min(speed,44+id%3)
  }
  if(s>=1340&&s<1581)x=(c.level?1:-1)*(3.22+id%3*3.25)
  if(s>1580&&s<1835){
    // Commit an AI driver to the nearest free takeoff lane. There is no
    // attempt to change the destination once the front axle leaves the lip.
    if(c.exitLane==null)c.exitLane=clamp(Math.round((c.x-1.75)/3.5)*3.5+1.75,-10.22,10.22)
    x=c.exitLane
    speed=Math.min(speed,39.5+id%5)
  }
  if(s>=1835&&s<2050){
    x=c.exitLane>0?6.25:-5
    speed=min(speed,35)
  }
  if(s>=2050&&s<2480)x=c.level?2.5:-4.45
  if(s>2050&&s<2400&&c.level)x=clamp(c.lane*.28,-2.76,2.76)
  if(s>=2400&&s<2582)x=(c.level?1:-1)*(3.22+id%3*3.04)
  if(s>2600&&s<2995)x=id%2?8:-7
  if(s>2995&&s<3160)x=id%4===2?0:Math.sign(c.lane)*8
  if(s>3600&&s<3840)x=id%3===0?1:-6.74
  if(s>3920&&s<4410)x=3.4+id%3*2.56
  if(s>4410&&s<4930)x=clamp(c.lane*.56,-1,8)
  if(s>=4930&&s<5220)x=-2.71
  let brake=0
  for(const other of g.field){
    if(c===other||other.out||abs(c.position.y-other.position.y)>2.28)continue
    const distance=other.s-s
    if(distance<0||distance>max(22,.78*v)||abs(c.x-other.x)>2.48)continue
    const closing=v-other.speed
    if(distance<6+max(0,closing)*.81+max(0,closing)**2/29&&closing>1)brake=1
    if(distance<9.8&&other.speed<v-.9)brake=max(brake,.78)
    if(distance>6&&s>349&&s<720&&!c.level&&other.speed<v-3)x=clamp(other.x+(c.x>other.x?3.75:-3.75),-10,2.6)
  }
  const curvature=abs(track.angle(d+17)-track.angle(d-13))/30
  speed=min(speed,Math.sqrt(13.3/max(.0005,curvature)))
  track.at(d,x,0,goal).sub(c.position)
  const angle=atan2(goal.dot(c.across),goal.dot(c.forward))
  const steer=atan2(2*c.wheelBase*sin(angle),Math.max(4,Math.hypot(goal.x,goal.z)))
  const input=clamp(steer/max(.045,.521/(1+.0085*v*v))*1.06,-1,1)
  if(v>speed+2)brake=max(brake,min(1,(v-speed)/7))
  return [input,brake?0:clamp((speed-v)*.24+.14,0,1),brake,false,false]
}

export function makeSession(track,signal=()=>{}){
  const player={kind:'hero',id:0,grid:0,lane:1.75}
  const field=[player]
  for(let j=0;j<4;j++)for(let i=0;i<6;i++){
    if(j===0&&(i===2||i===3))continue
    const id=field.length
    const kind=j===2&&i===3?'truck':id===4||id===11?'bike':['sports','black','classic','sports','black'][id%5]
    field.push({id,kind,grid:1.1+j*10.7+.56*(i%2),lane:(i-2.5)*4.24,delay:.17+.043*(id%7),
      vmax:kind==='bike'?58:46+((id*13)%17)*.79})
  }
  const g={player,field,events:breaks.map(b=>({...b,age:-1})),leaves:gates.map(()=>0),open:0,finalStrike:false,
    stage:'walk',time:0,go:false,pad:null}
  traffic(g)
  const engine=driveEngine(track,g)
  g.mint=mint(g,signal)
  function reset(){
    accumulator=0
    for(const e of g.events)e.age=-1
    traffic(g)
    Object.assign(g,{stage:'walk',time:0,blockAge:0,slamAge:-1,transfers:0,completedJumps:[],entry:0,go:false,
      lights:0,rank:field.length,elapsed:0,open:0,shock:0,flash:0,hits:0,branch:'',toaster:'',finishTime:0,
      cool:0,roared:false,stomp:false,finalRoar:false,finalStrike:false,apeStrike:0,rexBite:false,beastContacts:[],
      pad:null,gorilla:null,facadeHit:0,impactPosition:null})
    engine.reset();g.mint.reset()
  }
  function board(){if(g.stage==='walk'){g.stage='entry';signal('door')}}
  function startGrid(){reset();board();g.entry=4.78}
  function impact(f){
    if(g.cool>0)return
    g.shock=f;g.cool=.27;g.hits++;signal('hit',f)
  }
  function fail(c,reason){
    if(c.out)return
    if(c.id){g.mint.scatter(c);c.out=.001;return}
    if(g.stage!=='race')return
    g.mint.scatter(c)
    g.stage='eliminated';g.finishTime=g.elapsed;g.toaster=reason
    g.impactPosition=player.position.clone();g.impactRotation=player.rotation.clone()
    g.flash=.29;g.shock=1;g.hits++;signal('hit',1)
  }
  let held
  const button=(a,b)=>held.has(a)||held.has(b)
  function driver(c){
    if(c.id)return opponent(track,g,c)
    if(g.stage==='eliminated')return [0,0,1,true,false]
    const pad=g.pad
    const analog=pad?.axes?.[0]??0
    const steer=+button('KeyD','ArrowRight')-+button('KeyA','ArrowLeft')||
      (abs(analog)>.085?Math.sign(analog)*(abs(analog)-.085)/.915:0)
    const throttle=+button('KeyW','ArrowUp')||pad?.buttons?.[7]?.value||0
    const decel=+button('KeyS','ArrowDown')||pad?.buttons?.[6]?.value||0
    const brake=decel&&c.zSpeed>.68?decel:throttle&&c.zSpeed<-.68?throttle:0
    return [steer,brake?0:throttle-decel*.63,brake,held.has('Space')||pad?.buttons?.[0]?.pressed,button('ShiftLeft','ShiftRight')||pad?.buttons?.[1]?.pressed]
  }
  function events(dt){
    const s=player.s
    for(const e of g.events){
      if(e.age<0&&(s>=e.s-e.lead||e.s>4000&&g.apeStrike>=e.s-e.lead)){
        e.age=0
        if(e.s!==3110){g.shock=e.s>4000?.79:.52;g.flash=e.s<3000?.24:.09;signal(e.s>4000?'stomp':'blast')}
      }
      if(e.age>=0)e.age+=dt
    }
    if(s>5321&&!g.finalRoar){g.finalRoar=true;signal('roar')}
    if((s>=5348||g.apeStrike>=5348)&&!g.finalStrike){
      g.finalStrike=true;g.shock=1;g.slamAge=0;signal('stomp');g.flash=.26
    }
    if(g.rexBite&&!g.stomp){g.stomp=true;g.shock=.55;signal('roar');signal('stomp')}
    if(s>4030&&!g.roared){g.roared=true;signal('roar')}
    g.open=max(g.open,openAt(s))
  }
  function tick(dt){
    g.time+=dt;g.shock*=Math.exp(-dt*5.2);g.flash*=Math.exp(-dt*7.3)
    g.cool=max(0,g.cool-dt)
    if(!g.go){
      g.entry+=dt
      if(g.entry>=4.8)g.stage='lights'
      const n=clamp(1+Math.floor((g.entry-4.96)/.62),0,6)
      if(n>g.lights){g.lights=n;signal(n===6?'go':'beep')}
      if(n===6){g.stage='race';g.go=true}
      return
    }
    if(g.stage==='eliminated')g.blockAge+=dt
    g.elapsed+=dt
    if(g.slamAge>=0)g.slamAge+=dt
    tickTraffic(g,dt,signal)
    events(dt)
    const gate=player.gate,air=player.air
    if(g.blockAge<2.12)engine.advance(driver,impact,fail)
    if(player.s>145&&!g.branch)g.branch=player.level?'下层':'上层'
    if(gate&&!player.gate&&player.s>=gate.end)g.transfers++
    if(!player.contacts&&air<.09){
      const j=jumps.find(j=>abs(j.s-player.s)<8)
      if(j&&!player.flight){player.flight=j;signal('lift')}
    }
    if(player.contacts&&air>0){
      if(air>.24){signal('land');g.shock=max(g.shock,min(.5,air*.27))}
      if(player.flight&&player.s>=player.flight.end)g.completedJumps.push(player.flight.s)
      player.flight=null
    }
    if(g.beastContacts.length){
      for(const c of field){
        if(c.out||c.s<3500)continue
        const kind=touchesBeast(c,g.beastContacts)
        if(kind)fail(c,kind==='jaw'?'被恐龙咬中':kind==='foot'?'被恐龙踩中':'遭巨猩重击')
      }
    }
    g.mint.advance(dt)
    if(g.stage==='race')g.rank=1+field.filter(c=>c.id&&!c.out&&c.s>player.s).length
  }
  let accumulator=0
  function advance(dt,keys){
    if(g.stage==='walk')return
    held=keys;accumulator+=min(max(0,dt),.3)
    while(accumulator+1e-9>=physicsStep){
      tick(physicsStep)
      accumulator-=physicsStep
    }
  }
  reset()
  return Object.assign(g,{reset,board,startGrid,advance,engine})
}
