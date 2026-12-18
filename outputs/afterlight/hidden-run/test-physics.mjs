import assert from 'node:assert/strict'
import {Vector3} from 'three'
import {initPhysics,physicsStep} from './src/race-engine.js'
import {createTrack} from './src/race-path.js'
import {makeSession,touchesBeast} from './src/race-session.js'
import {gates,deckHeight} from './src/race-decks.js'

await initPhysics()
const track=createTrack(),signals=[]
const g=makeSession(track,event=>signals.push(event)),p=g.player
const idle=new Set(),gas=new Set(['KeyW']),reverse=new Set(['KeyS']),handbrake=new Set(['Space','KeyD'])
const dt=physicsStep,near=(a,b,e=.03)=>assert(Math.abs(a-b)<e,a+' differs from '+b)
function run(seconds,keys=idle,until=Infinity){
  for(let i=0;i<Math.round(seconds/dt)&&p.s<until;i++)g.advance(dt,keys)
}
function solo(s,x,speed=0,level=0,height=deckHeight(s,level)){
  g.startGrid()
  for(const c of g.field.slice(1)){
    c.out=4
    c.chassis.setEnabled(false)
  }
  g.engine.place(p,s,x,level,speed,track.angle(s),height)
  g.go=true;g.stage='race';g.pad=null;signals.length=0
}
function alive(){
  assert.equal(g.stage,'race','Unexpected crash at '+p.s+' '+g.toaster)
  assert(p.chassis.isEnabled())
  assert([p.x,p.y,p.s,p.heading,p.speed,p.slip,p.damage,...p.wheels,...p.suspension].every(Number.isFinite))
}
function eliminated(reason){
  assert.equal(g.stage,'eliminated','Expected elimination at '+p.s)
  if(reason)assert.match(g.toaster,reason)
  assert(g.impactPosition&&signals.includes('hit'))
  const finish=g.finishTime
  run(2.3,new Set(['KeyR','KeyW','ShiftLeft']))
  assert.equal(g.stage,'eliminated')
  assert.equal(g.finishTime,finish)
  assert(!signals.includes('rescue'))
  const stopped=p.position.clone()
  run(.35,gas)
  near(stopped.distanceTo(p.position),0,.001)
}
function clean(stage){
  assert.equal(g.stage,stage)
  assert(!g.go&&!g.open&&!g.finalStrike&&!g.elapsed&&!g.blockAge&&!g.hits&&!g.impactPosition)
  assert.equal(g.completedJumps.length,0)
  assert.equal(g.pad,null)
  assert(g.field.every(c=>!c.flight&&!c.gate))
  assert(g.events.every(e=>e.age===-1)&&g.leaves.every(x=>!x))
  assert(g.field.every(c=>c.chassis.isEnabled()&&!c.out&&!c.damage&&!c.air&&!c.speed))
  assert(g.beastContacts.length===0&&g.trucks.every(h=>!h.active))
  near(p.s,0);near(p.x,p.lane)
  near(p.wheels.length(),0);near(p.suspension.length(),0)
}
// The helper controls only the gamepad steering axis and throttle. The
// chassis retains yaw, pitch, momentum and gravity throughout the flight.
function crossBridge(speed){
  solo(1580,-4,speed)
  let freeFlight=0,takeoff=0
  for(let i=0;i<18/dt&&g.stage==='race'&&p.s<(speed>48?1890:1852);i++){
    const v=p.speed,look=8+.48*v
    const d=track.at(p.s+look,-4).sub(p.position)
    const bearing=Math.atan2(d.dot(p.across),d.dot(p.forward))
    const steer=Math.atan2(2*p.wheelBase*Math.sin(bearing),Math.hypot(d.x,d.z))
    const axis=steer/Math.max(.045,.521/(1+.0085*v*v))
    g.pad={axes:[Math.sign(axis)*(.085+Math.min(.915,Math.abs(axis)*.97))]}
    g.advance(dt,v<speed&&p.s<1702?gas:idle)
    if(!takeoff&&p.s>=1702)takeoff=v
    if(!p.contacts)freeFlight=Math.max(freeFlight,p.air)
  }
  assert(freeFlight>1.2&&signals.includes('lift'))
  near(takeoff,speed,1.2)
  console.log('Bridge',takeoff.toFixed(1),'m/s,',freeFlight.toFixed(2),'s airborne,',g.stage,p.s.toFixed(1))
}
try{
  // The only race with rivals. Neither walking nor holding the accelerator
  // before green can move the car. Waiting after green lets rivals pass.
  run(.3,gas);clean('walk')
  g.board();g.board()
  run(7.97,gas)
  assert.equal(g.stage,'lights')
  assert(g.field.every(c=>Math.abs(c.s-c.grid)<.05))
  assert.equal(signals.filter(s=>s==='beep').length,5)
  run(1.9)
  alive();near(p.s,0,.08)
  assert.equal(signals.filter(s=>s==='go').length,1)
  assert(g.field[1].s>g.field[1].grid+3)
  assert.equal(p.contacts,4)
  console.log('Grid, lights and throttle hold passed')

  // The wheels lose contact in a drop and reload the suspension on landing.
  solo(30,2,0,0,1.2)
  run(.18);assert(p.contacts===0&&p.velocity.y<0)
  const airborne=p.suspension.clone()
  run(.95);alive()
  assert(p.contacts===4&&p.suspension.clone().sub(airborne).length()>.08)
  near(p.y,0,.08)
  solo(50,0)
  run(1.8,reverse);assert(p.s<46&&p.zSpeed<0)
  run(2.55,gas);assert(p.zSpeed>12&&p.wheels.length()>1)
  const speed=p.zSpeed
  run(.34,handbrake);alive()
  assert(p.brake&&p.steer>0&&p.zSpeed<speed&&Math.abs(p.slip)>.02)
  // Releasing the steering in a left bend must not steer the car to the lane.
  solo(1840,-4,34)
  const heading=p.heading
  run(.94);alive()
  near(p.heading,heading,.04)
  assert(p.x>-2.6&&p.heading-track.angle(p.s)>.1)
  console.log('Suspension, reverse, handbrake and free heading passed')

  for(const level of [0,1]){
    solo(130,level?7:-7,36)
    run(7,gas,344);alive()
    assert(p.s>=344&&p.level===level&&p.contacts===4)
    near(p.y,deckHeight(p.s,level),.12)
  }
  for(const [i,q] of gates.entries()){
    solo(q.s-8,q.x+4,33,q.from)
    run(2.6,gas,(q.s+q.end)/2);alive()
    assert(p.gate===q&&g.leaves[i]>.99&&p.y<-2&&p.y>-7)
    run(4,gas,q.end+43);alive()
    assert(p.s>=q.end+43&&p.level===q.to&&!p.gate&&p.contacts>=2)
    assert.equal(g.transfers,1)
    near(p.y,deckHeight(p.s,q.to),.15)
  }
  console.log('Both initial decks and',gates.length,'physical transfers passed')
  // At the mouth of the inactive level a straight run into the taper must
  // meet the steel guard before the opening, not fall through the surface.
  for(const q of gates.filter(q=>q.x>0)){
    solo(q.s-64,8,42,q.to)
    run(2,idle,q.s+5)
    console.log('Taper',q.s,p.s.toFixed(1),p.x.toFixed(1),p.y.toFixed(2),g.hits,g.toaster)
    assert(p.x<q.x-1&&p.contacts>0||g.stage==='eliminated'&&g.toaster.includes('护栏'))
  }

  // Same XZ but different decks. A burst from below cannot be cashed in.
  solo(600,0)
  g.mint.scatter({...p,id:2,kind:'sports',position:p.position.clone().setY(p.position.y-8.9)})
  run(.76);alive();assert.equal(g.gold,0);assert.equal(g.mint.tokens.length,32)
  solo(610,0)
  g.mint.scatter({...p,id:1,kind:'sports'})
  run(.66);alive()
  assert.equal(g.gold,32);assert.equal(g.minted,g.gold);assert(signals.includes('coin'))
  g.mint.scatter(p);run(.78);assert.equal(g.gold,32)
  g.startGrid();assert.equal(g.gold,0);assert.equal(g.mint.tokens.length,0)
  console.log('Coin height, burst, collection, ownership and reset passed.')
  // Cross the trailer during its hold. Only the gap under its load is clear.
  for(const s of [2170,2394])for(const x of [0,-7,8]){
    solo(s-10,x,32,1)
    g.elapsed=3;g.trucks.find(a=>a.s===s).at=0
    run(.65)
    if(x===0){alive();assert(p.s>s+8&&p.level===1&&p.contacts===4)}
    else eliminated(/半挂车/)
  }
  solo(550,7,40,1);run(1.3)
  eliminated(/路障/)
  solo(1090,-9,37,1);run(.32)
  eliminated(/电车/)
  console.log('Truck clearance, axles, tram and barricade passed')

  // A point just outside each limb, or over the hood, leaves empty space.
  // Rotate all probes with the chassis on the Chinatown approach.
  for(const kind of ['foot','jaw']){
    solo(3810,-2)
    run(.12);alive()
    const sphere=(x,y,z,r)=>({...new Vector3(x,y,z).applyQuaternion(p.rotation).add(p.position),kind,r})
    const outside=[sphere(-2.4,.6,0,1),sphere(2.4,.6,0,1),sphere(0,1.45,-1.85,.33)]
    assert.equal(touchesBeast(p,outside),null)
    g.beastContacts=outside;run(.05);alive()
    const b=kind==='foot'?sphere(1.63,.44,.3,.89):sphere(0,1.75,.26,.64)
    assert.equal(touchesBeast(p,[b]),kind)
    g.beastContacts=[b];run(.04)
    eliminated(kind==='foot'?/踩/:/咬/)
  }
  console.log('Oriented foot and jaw narrow phase passed')

  crossBridge(18)
  assert(p.s>1702&&p.s<1747)
  eliminated()
  g.startGrid();clean('entry')
  crossBridge(42)
  alive()
  assert(p.s>=1852&&p.contacts===4&&signals.includes('land'))
  assert.deepEqual(g.completedJumps,[1702])
  crossBridge(52)
  alive(); assert(p.s>=1820)
  solo(5330,-2,46);run(2.1)
  assert(g.finalStrike)
  eliminated(/巨猩/)
  g.startGrid();clean('entry')
  g.reset();clean('walk')
  console.log('Elimination, park collapse and clean restart passed')
}finally{
  g.engine.dispose()
}
