import assert from 'node:assert/strict'
import test from 'node:test'
import { Run, contact, gateSeconds, readSave, settle, stages, trailLength } from '../src/game.ts'
import {
  bounty, capacity, cleared, fit, forkLane, forkMod, hazard, loadPreset, medals, parts, used,
} from '../src/tactics.ts'

const dt = 1/60
function step(r,n=1) {
  for(let i=0;i<n;i++) r.step(dt)
}
function until(r,done,limit=1800) {
  for(let i=0;i<limit && !done() && r.status==='running';i++) step(r)
  assert.ok(done(),'Unexpected phase '+r.phase+' on stage '+(r.stage+1))
}
const profile = (count,extra={}) => readSave(JSON.stringify({
  stars:Array(count).fill(3), stage:Math.min(count,stages.length-1), ...extra,
}))
const index = id => parts.findIndex(p=>p.id===id)
// Isolate effects from the campaign's star bonuses and rank scaling.
function run(stage,ids=[],hard=false,rank=1) {
  const loadout=['','','']
  for(const id of ids)loadout[parts[index(id)].slot]=id
  return new Run(stage,0,rank,()=>.5,undefined,0,{hard,loadout})
}
function hitList(r) { return r.events.filter(e=>e.type==='hit') }
function goTo(r,lane) {
  r.move(Math.sign(lane-r.destination))
}
function nextFork(ids=[]) {
  const r=run(1,ids)
  // Stage two's first and second waves are in the left lane.
  r.waveTime=r.course.duration
  step(r)
  assert.equal(r.gate.lane,r.lane)
  assert.equal(r.fork.mod,'blast')
  return r
}

test('2.0 profiles keep progress; unearned medals, wrong sockets and locked parts are rejected',()=>{
  const old=profile(4,{ranks:[5,0,0],gold:425})
  assert.equal(old.gold,425)
  assert.equal(old.ranks[0],5)
  assert.equal(cleared(old),4)
  assert.deepEqual(old.loadout,['','',''])
  assert.equal(medals(old),0)
  assert.equal(old.hard,false)
  assert.equal(old.quick,false)
  const invalid=profile(4,{bounties:Array(48).fill(true),loadout:['coil','arc','triad'],hard:1})
  assert.deepEqual(invalid.loadout,['','',''])
  assert.equal(medals(invalid),4)
  assert.equal(invalid.hard,false)
  const save=profile(45,{loadout:['arc','reserve','triad'],hard:true,quick:true})
  assert.equal(capacity(save),7)
  assert.ok(used(save)<=capacity(save))
  assert.deepEqual(readSave(JSON.stringify(save)),save)
})

test('Power tracks distinct clears, swapping is free and over-budget fits are atomic',()=>{
  for(const [count,power] of [[0,2],[3,2],[4,3],[10,4],[18,5],[27,6],[36,7],[48,7]]){
    assert.equal(capacity(profile(count)),power)
    assert.equal(capacity(profile(count,{stars:Array(count).fill(1)})),power)
  }
  const s=profile(5)
  for(const id of ['split','bumper','primer'])assert.ok(fit(s,index(id)))
  const before=structuredClone(s)
  for(const id of ['heavy','arc','nonexistent'])assert.equal(fit(s,index(id)),false)
  assert.deepEqual(s,before)
  assert.ok(fit(s,index('bumper')))
  assert.ok(fit(s,index('heavy')))
  assert.deepEqual(s.loadout,['heavy','','primer'])
  assert.equal(used(s),capacity(s))
  assert.equal(s.gold,0)
})

test('Every recommended build respects the clear threshold, socket and budget without editing the save',()=>{
  for(let stage=0;stage<stages.length;stage++){
    const s=profile(stage)
    const loadout=loadPreset(s)
    assert.deepEqual(s.loadout,['','',''])
    assert.ok(used({...s,loadout})<=capacity(s))
    for(const [slot,id] of loadout.entries()){
      if(id)assert.ok(parts.some(p=>p.id===id && p.slot===slot && p.at<=stage),id)
    }
  }
})

test('Tactical exits are adjacent to both the main gate and next trail, away from rescue gates',()=>{
  for(const [stage,course] of stages.entries()){
    const choices=[]
    for(let wave=1;wave<=course.waves;wave++){
      const effect=forkMod(stage,wave)
      if(!effect)continue
      choices.push(effect)
      assert.ok([2,4,6].includes(wave))
      const exit=forkLane(course.route,wave)
      assert.ok([-1,0,1].includes(exit))
      assert.equal(Math.abs(course.route[wave-1]-exit),1)
      assert.ok(Math.abs(course.route[wave]-exit)<=1)
    }
    if(!stage)assert.deepEqual(choices,[])
    else assert.ok(choices.length>=2)
    if(hazard(stage).key==='full')assert.equal(new Set(choices).size,3)
    if(hazard(stage).key==='stack')assert.ok(new Set(choices).size<choices.length)
  }
})

test('Only the physical gate at contact pays out, even if the other one was blue',()=>{
  const r=nextFork()
  const {gate:main,fork}=r
  const initial=fork.value
  step(r,Math.round(gateSeconds/dt)-27)
  assert.ok(main.value>0)
  assert.equal(fork.value,initial)
  goTo(r,fork.lane)
  step(r,27)
  assert.ok(fork.value<0)
  assert.equal(r.gatePower+r.gateRate,0)
  assert.equal(r.mods.blast,0)
  assert.equal(r.tacticalGates,0)
  assert.equal(r.hp,r.maxHp-Math.min(12,-fork.value))
  const passes=r.events.filter(e=>e.type==='gatePass')
  assert.equal(passes.length,1)
  assert.equal(passes[0].lane,fork.lane)
  assert.equal(passes[0].value,fork.value)
})

test('Fork charge is independent, the pack follows the chosen side, and its trail leads to the next gate',()=>{
  const r=nextFork(['echo'])
  const {gate:main,fork}=r
  const start=fork.value
  step(r,42)
  assert.ok(main.shots>0)
  assert.equal(fork.value,start)
  goTo(r,fork.lane)
  until(r,()=>r.lane===fork.lane)
  const frozen=main.value
  until(r,()=>!r.gate)
  assert.equal(main.value,frozen)
  assert.equal(fork.value,start+fork.shots*r.hero.gateStep)
  assert.ok(fork.value>0)
  assert.equal(r.gatePower,fork.value)
  assert.equal(r.mods.blast,2)
  assert.equal(r.tacticalGates,1)
  const seen=new Set()
  for(let f=0;f<r.course.duration*60 && r.phase==='combat';f++){
    assert.equal(r.targetLane,fork.lane)
    for(const e of r.enemies){
      assert.equal(e.lane,fork.lane)
      seen.add(e.id)
    }
    step(r)
  }
  assert.equal(seen.size,r.course.packs[1].flat().length)
  assert.equal(r.gifts.length,trailLength)
  const trail=r.targetLane
  assert.ok(Math.abs(trail-fork.lane)<=1)
  goTo(r,trail)
  until(r,()=>!!r.gate)
  assert.equal(r.gate.lane,trail)
  assert.equal(r.fork,undefined)
  assert.equal(r.items,trailLength)
})

test('Split ammo hits only the next live enemy and armor-piercing ammo counters hard heavy armor',()=>{
  const r=run(0,['split'])
  const front=r.spawn(-1,2,12)
  const back=r.spawn(-1,2,15)
  r.spawn(-1,2,18)
  step(r)
  assert.deepEqual(hitList(r).map(h=>[h.id,h.value]),[[front.id,12],[back.id,5]])
  const armor=run(12,[],true).spawn(-1,2,16)
  const pierce=run(12,['heavy'],true)
  const heavy=pierce.spawn(-1,2,16)
  assert.ok(Math.abs(armor.max-heavy.max*2)<=1)
  assert.equal(run(12,['tracker'],true).spawn(-1,2,16).max,heavy.max)
  step(pierce)
  assert.equal(hitList(pierce)[0].value,Math.round(pierce.power*1.32))
})

test('Extra burst rounds do not advance the three-shot trigger or charge gates',()=>{
  const r=run(0,['burst'])
  r.spawn(-1,2,23).hp=1000
  const counts=[]
  for(let f=0;f<=60;f++){
    step(r)
    if(r.events.length)counts.push(hitList(r).length)
    r.events.length=0
  }
  assert.deepEqual(counts,[1,1,2,1,1,2,1])
  const g=nextFork(['burst'])
  const start=g.gate.value
  step(g,120)
  assert.equal(g.gate.value,start+g.shots*g.hero.gateStep)
})

test('Shatter rewards sustained fire on frozen enemies and tracking changes the mark cadence',()=>{
  const fourth=[]
  for(const ids of [['cryo'],['cryo','shatter']]){
    const r=run(0,ids)
    r.mods.mark=1
    const target=r.spawn(-1,2,20)
    step(r,31)
    const hits=hitList(r)
    assert.equal(hits[0].value,12)
    assert.equal(hits[1].value,14)
    assert.ok(target.frozenUntil>r.time)
    assert.equal(r.freezeCount,1)
    assert.equal(hits[3].mod,'mark')
    assert.equal(r.markCount,1)
    fourth.push(hits[3].value)
  }
  assert.equal(fourth[1]-fourth[0],12)
  for(const rear of [0,3]){
    const r=run(0,['arc','tracker'])
    for(let i=0;i<=rear;i++)r.spawn(-1,2,13+i*3)
    step(r,21)
    const marks=hitList(r).filter(hit=>hit.mod==='mark')
    assert.equal(r.markCount,1)
    assert.deepEqual(marks.map(h=>h.value),rear ? [19,12,12] : [31])
  }
})

test('Primer hits up to two rear enemies, prevents recursive kills and repairs on the tenth splash',()=>{
  const r=run(0,['primer'])
  r.hp-=12
  r.mods.blast=1
  for(let i=0;i<5;i++){
    r.enemies=[]
    for(let j=0;j<4;j++)r.spawn(-1,0,12+j*3).hp=1
    r.sinceShot=1
    step(r)
    assert.equal(r.enemies[3].hp,1)
    assert.equal(r.hp,r.maxHp-(i<4?12:4))
  }
  assert.equal(r.splashCount,10)
  assert.equal(r.kills,15)
  assert.equal(r.gold,30)
})

test('Collecting an entire trail clears interference and charges the coil for both doors',()=>{
  for(const count of [trailLength-1,trailLength]){
    const r=run(30,['coil'],true)
    for(let i=0;i<count;i++)r.gifts.push({id:++r.serial,kind:'coin',z:-contact-.01,lane:r.lane})
    step(r)
    r.waveTime=r.course.duration
    step(r)
    assert.equal(r.gate.value,r.course.gates[1].value+(count===trailLength?5:-7))
    assert.equal(r.fork.value,r.gate.value-9)
  }
})

test('Nitro replaces a shield, waits through the gate, then expires after seven seconds',()=>{
  const r=run(0,['nitro'])
  r.gifts.push({id:++r.serial,kind:'shield',z:-contact-.01,lane:r.lane})
  step(r)
  assert.equal(r.shield,0)
  r.waveTime=-dt
  step(r)
  assert.equal(r.frequency,r.rate)
  until(r,()=>!r.gate)
  assert.equal(r.frequency,r.rate*1.4)
  step(r,421)
  assert.equal(r.frequency,r.rate)
})

test('A shield takes the collision before the bumper, reserve revives once, and timeout bypasses both',()=>{
  const crash=r=>{
    r.spawn(-1,0,contact+.01)
    step(r)
  }
  const b=run(0,['bumper'])
  b.shield=1
  crash(b)
  assert.equal(b.hp,b.maxHp)
  step(b,45)
  crash(b)
  assert.equal(b.hp,b.maxHp-5)
  step(b,45)
  crash(b)
  assert.equal(b.hp,b.maxHp-15)
  const r=run(0,['reserve'])
  r.hp=1
  crash(r)
  assert.equal(r.shield,2)
  assert.equal(r.hp,Math.ceil(r.maxHp*.4))
  step(r,45)
  r.shield=0
  r.hp=1
  crash(r)
  assert.equal(r.status,'lost')
  const late=run(47,['reserve'],true)
  late.wave=late.course.waves
  late.waveTime=late.course.duration
  step(late)
  assert.equal(late.limit,24)
  late.bossTimer=late.limit-dt/2
  step(late)
  assert.equal(late.status,'lost')
})

test('Frost extends the warning; a late successful dodge also refills the rebound shield',()=>{
  for(const late of [false,true]){
    const r=run(24,['rebound'],true)
    r.mods.frost=1
    for(let i=0;i<2;i++){
      goTo(r,r.course.route.at(-1))
      step(r,45)
    }
    r.wave=r.course.waves
    r.waveTime=r.course.duration
    step(r)
    until(r,()=>!!r.warning)
    assert.ok(r.warning.duration>r.course.warningTime)
    if(late)until(r,()=>r.warning.remaining<=.7)
    goTo(r,r.targetLane)
    until(r,()=>!r.warning)
    assert.equal(r.counter,true)
    assert.equal(r.exposed,true)
    assert.equal(r.shield,late?1:0)
    r.events=[]
    step(r,90)
    const hits=hitList(r)
    assert.ok(hits.length>=3 && hits.every(e=>e.crit))
    step(r,45)
    assert.equal(r.counter,false)
    assert.equal(r.exposed,true)
    step(r,60)
    assert.equal(r.exposed,false)
  }
})

test('Triad rewards a repeated type with a shield; three distinct tactical doors grant continuous criticals',()=>{
  const repeat=nextFork(['triad'])
  repeat.mods.blast=1
  goTo(repeat,repeat.fork.lane)
  until(repeat,()=>!repeat.gate)
  assert.equal(repeat.shield,1)
  assert.ok(!repeat.triad)

  const r=new Run(47,0,20,()=>.5,undefined,135,{loadout:['','','triad'],hard:false})
  let poweredHits=0
  for(let f=0;f<60*230 && r.status==='running';f++){
    goTo(r,r.fork?.lane??r.targetLane)
    step(r)
    if(r.triad){
      for(const hit of hitList(r).filter(e=>e.first)){
        assert.ok(hit.crit)
        poweredHits++
      }
    }
    r.events.length=0
  }
  assert.equal(r.tacticalGates,3)
  assert.deepEqual(r.mods,{blast:1,frost:1,mark:1})
  assert.ok(poweredHits>10)
  assert.equal(r.status,'won')
  assert.deepEqual(run(47,['triad']).mods,{blast:0,frost:0,mark:0})
})

test('High-risk road penalties pierce shields on missed gates or escaping enemies only in their chapters',()=>{
  const red=run(0,[],true)
  red.shield=2
  red.waveTime=-dt
  goTo(red,0)
  step(red)
  until(red,()=>!red.gate)
  assert.equal(red.shield,2)
  assert.equal(red.hp,red.maxHp-25)
  for(const hard of [false,true]){
    const r=run(36,[],hard)
    r.shield=1
    r.spawn(0,0,contact+.01)
    step(r)
    assert.equal(r.shield,1)
    assert.equal(r.hp,r.maxHp-(hard?6:0))
  }
})

test('A missed contract still progresses the campaign; a first medal pays once and the sixth grants one power',()=>{
  const s=profile(5,{bounties:Array(5).fill(true)})
  const initial=capacity(s)
  function finish(hard,status,time) {
    const r=run(5,[],hard)
    r.status=status
    r.bossTimer=time
    const balance=s.gold
    const amount=settle(s,r)
    assert.equal(settle(s,r),amount)
    assert.equal(s.gold,balance+amount)
    return r
  }
  assert.equal(finish(true,'won',21).extraGold,0)
  assert.equal(s.stage,6)
  assert.equal(finish(false,'won',15).extraGold,0)
  assert.equal(finish(true,'lost',15).extraGold,0)
  assert.equal(medals(s),5)
  const success=finish(true,'won',18)
  assert.equal(success.extraGold,bounty(5))
  assert.equal(capacity(s),initial+1)
  const retry=finish(true,'won',18)
  assert.equal(retry.extraGold,0)
  assert.equal(success.payout-retry.payout,bounty(5))
  assert.equal(medals(s),6)
  assert.equal(medals(readSave(JSON.stringify(s))),6)
  const late=profile(45,{bounties:s.bounties,loadout:['arc','reserve','tracker']})
  assert.equal(used(late),8)
  assert.deepEqual(readSave(JSON.stringify(late)),late)
})

test('Even a fully slowed last pack leaves five seconds for the pickup trail',()=>{
  for(const stage of [0,11,29,47]){
    const r=run(stage)
    r.mods.frost=3
    r.hp=r.maxHp=10000
    r.power=0
    let trails=0,phase=r.phase
    for(let frame=0;frame<60*220&&!r.boss;frame++){
      goTo(r,r.targetLane)
      // Worst case, every enemy from the edge of firing range stays frozen.
      for(const e of r.enemies)if(e.z>=-26)e.frozenUntil=Infinity
      step(r)
      if(phase!==r.phase && r.phase==='supply'){
        trails++
        assert.equal(r.enemies.length,0)
        assert.ok(r.course.duration-r.waveTime>=5-dt-1e-6)
      }
      phase=r.phase
      r.events.length=0
    }
    assert.equal(trails,6)
    assert.equal(r.items,30)
  }
})

test('Live contract progress can meet the threshold but never pays before victory',()=>{
  const r=run(1,[],true)
  assert.deepEqual(r.objective,{text:'溅射 0/8',met:false})
  r.splashCount=7
  assert.deepEqual(r.objective,{text:'溅射 7/8',met:false})
  r.splashCount=9
  assert.deepEqual(r.objective,{text:'溅射 8/8',met:true})
  assert.equal(r.contractMet,false)
  r.status='won'
  assert.equal(r.contractMet,true)
  const timed=run(44,[],true)
  timed.boss=timed.spawn(-1,2,12,true)
  timed.bossTimer=16
  assert.ok(timed.objective.met)
  timed.bossTimer+=dt
  assert.deepEqual(timed.objective,{text:'委托超时',met:false})
})
