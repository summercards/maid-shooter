import test from 'node:test'
import assert from 'node:assert/strict'
import {
  Run, contact, cruiseSeconds, garage, gateSeconds, trailLength, heroes, invest, maxRank, readSave,
  settle, spacing, stages, starCount, trainPrice,
} from '../src/game.ts'

const dt = 1/60
function step(run, frames = 1) {
  for (let i=0; i<frames; i++) run.step(dt)
}
// Include the boss deadline and its death animation, but never wait forever
// if a wave fails to advance.
function frameLimit(course) {
  return Math.ceil((cruiseSeconds + course.waves * (gateSeconds + course.duration) + 33) / dt)
}
function steer(r, target = r.targetLane) {
  if (target !== r.destination) r.move(Math.sign(target - r.destination))
}

// Isolate a few frames of a real run, with only the specified enemies and items.
function road(hero = 0) {
  const run = new Run(0, hero, 1, () => .5)
  return run
}

test('Only the nearest live target in range and in the current lane is hit', () => {
  const r = road()
  const adjacent = r.spawn(0, 0, 5)
  const far = r.spawn(-1, 0, 29)
  step(r)
  assert.equal(r.shots, 0)
  assert.deepEqual(r.events, [])
  const rear = r.spawn(-1, 0, 20)
  const front = r.spawn(-1, 0, 14)
  front.hp = 1
  step(r)
  assert.equal(r.events[0].id, front.id)
  assert.equal(r.events[0].kill, true)
  assert.equal(front.death, 0)
  step(r, 10)
  assert.equal(r.events[1].id, rear.id)
  step(r, 12)
  assert.ok(!r.enemies.includes(front))
  assert.equal(r.kills, 1)
  assert.equal(far.hp, far.max)
  assert.equal(adjacent.hp, adjacent.max)
})

test('Lane changes use the truck centre at contact and when choosing a target', () => {
  const r = road()
  r.move(-1)
  assert.equal(r.destination, -1)
  r.move(1)
  step(r, 19)
  assert.ok(r.x < -spacing/2)
  assert.equal(r.lane, -1)
  r.spawn(-1, 2, contact+.01)
  r.spawn(-1, 1, 10)
  const target = r.spawn(0, 1, 18)
  step(r)
  assert.ok(r.x >= -spacing/2)
  assert.equal(r.lane, 0)
  assert.equal(r.hp, r.maxHp)
  assert.equal(r.events[0].id, target.id)
  r.move(1)
  r.move(1)
  step(r, 61)
  assert.equal(r.x, spacing)
})

test('A collision removes the enemy immediately and cannot count as a kill', () => {
  const r = road()
  const defeated = r.spawn(-1, 0, contact+.2)
  defeated.hp = 1
  step(r)
  assert.equal(r.kills, 1)
  r.spawn(-1, 0, contact+.05)
  r.spawn(-1, 2, contact+.05)
  step(r)
  assert.equal(r.enemies.length, 0)
  assert.equal(r.kills, 1)
  assert.equal(r.shots, 1)
  assert.equal(r.events.filter(e => e.type === 'hurt').length, 1)
  step(r, 60)
  r.hp = 1
  r.spawn(-1, 0, contact+.05)
  step(r)
  assert.equal(r.status, 'lost')
  assert.equal(r.stars, 0)
})

test('Supplies apply once in their lane and an active shield absorbs a collision', () => {
  const r = road()
  r.hp -= 5
  const give = (kind, lane = r.lane) => r.gifts.push({ id:++r.serial, z:-contact-.05, kind, lane })
  give('coin', 1)
  give('heal')
  give('shield')
  step(r)
  assert.equal(r.gold, 0)
  assert.equal(r.hp, r.maxHp)
  assert.equal(r.shield, 1)
  assert.equal(r.lastCoin,-Infinity)
  give('coin')
  r.spawn(-1, 2, contact+.01)
  step(r)
  assert.equal(r.gold, 5)
  assert.equal(r.lastCoin,r.time)
  assert.equal(r.gifts.length, 0)
  assert.equal(r.hp, r.maxHp)
  assert.equal(r.shield, 0)
  assert.ok(r.events.some(e => e.type === 'break'))
})

test('Each rider has a distinct passive ability', () => {
  const rose = road(0)
  rose.spawn(-1, 2, 20)
  step(rose, 45)
  assert.deepEqual(rose.events.map(e => e.crit), [false,false,false,false,true])
  const amber = road(1)
  amber.hp = amber.maxHp/2
  assert.equal(amber.frequency, amber.rate)
  amber.hp--
  assert.equal(amber.frequency, amber.rate*1.4)
  const rosalia = road(2)
  rosalia.kills = 5
  rosalia.hp -= 10
  rosalia.spawn(-1, 0, 9).hp = 1
  const rear = rosalia.spawn(-1, 0, 12)
  step(rosalia)
  assert.equal(rosalia.hp, rosalia.maxHp-5)
  assert.equal(rosalia.events[1].id, rear.id)
  assert.equal(rosalia.shots, 1)
})

test('Rank six improves each rider’s existing trait',()=>{
  for(const rank of [5,6]){
    const rose=new Run(0,0,rank)
    rose.spawn(-1,2,20)
    step(rose,35)
    assert.equal(rose.events[3].crit,rank===6)
    const amber=new Run(0,1,rank)
    step(amber,cruiseSeconds*60+60)
    const hits=amber.events.filter(e=>e.type==='gateHit')
    assert.equal(hits[2].value,rank===6 ? -8 : -9)
    const rosalia=new Run(0,2,rank)
    rosalia.kills=4
    rosalia.hp-=10
    rosalia.spawn(-1,0,9).hp=1
    step(rosalia)
    assert.equal(rosalia.maxHp-rosalia.hp,rank===6 ? 5 : 10)
  }
})

function bossFight(stage=0) {
  const r = new Run(stage,0,1,()=>.5)
  // Drive to the last trail's lane before jumping to the boss transition.
  for (let i=0; i<2; i++) {
    steer(r, r.course.route.at(-1))
    step(r, 45)
  }
  r.wave = r.course.waves
  r.waveTime = r.course.duration
  step(r)
  assert.equal(r.boss.lane, r.lane)
  return r
}

test('The boss telegraphs a lane, then changes targeting lane only when it crosses over', () => {
  const r = bossFight()
  r.boss.hp=5000
  step(r, 340)
  assert.equal(r.warning.lane, 1)
  assert.equal(r.warning.nextLane, 0)
  assert.equal(r.boss.lane, 1)
  steer(r)
  step(r, Math.ceil(r.warning.remaining/dt))
  assert.equal(r.warning, null)
  assert.equal(r.hp, r.maxHp)
  assert.equal(r.boss.lane, 1)
  step(r, 30)
  assert.equal(r.boss.lane, 0)
  assert.equal(r.boss.x, 0)
  step(r,240)
  assert.equal(r.warning,null)
  step(r,70)
  assert.equal(r.warning.lane,0)
  assert.equal(Math.abs(r.warning.nextLane),1)
})

test('A timely final hit wins after the death animation, timeout loses without a kill', () => {
  const r = bossFight()
  step(r, 100)
  r.boss.hp = 1
  r.bossTimer = 32 - 2*dt
  r.sinceShot = 1
  step(r)
  assert.equal(r.boss.hp, 0)
  assert.equal(r.status, 'running')
  step(r, 40)
  assert.equal(r.status, 'won')
  assert.ok(r.bossTimer < 32)
  const late = bossFight()
  late.bossTimer = 32-dt/2
  step(late)
  assert.equal(late.status, 'lost')
  assert.equal(late.kills, 0)
})

test('Sprint, double charges, rage and the final boss have different warning patterns',()=>{
  function alerts(style,enraged=false){
    const r=bossFight(stages.findIndex(s=>s.style===style))
    if(enraged)r.boss.hp=r.boss.max/2
    const times=[]
    for(let f=0;f<20*60 && times.length<3;f++){
      steer(r)
      step(r)
      if(r.events.some(e=>e.type==='alert'))times.push(r.bossTimer)
      r.events.length=0
    }
    assert.equal(times.length,3)
    return times.map((t,i)=>Math.round((t-(times[i-1]??0))*10)/10)
  }
  assert.ok(alerts('sprint')[0]<alerts('chase')[0])
  assert.deepEqual(alerts('double').slice(1),[3.1,7.4])
  assert.ok(alerts('rage',true)[1]<alerts('rage')[1])
  assert.notDeepEqual(alerts('final'),alerts('double'))
  assert.deepEqual(alerts('final',true),alerts('double'))
})

test('Dodging a shell or final charge opens a brief double damage window',()=>{
  for(const style of ['shell','final'])for(const dodge of [true,false]){
    const r=bossFight(stages.findIndex(s=>s.style===style))
    step(r,340)
    if(dodge)steer(r)
    step(r,Math.ceil(r.warning.remaining/dt))
    assert.equal(r.vulnerable,dodge)
    assert.equal(r.hp===r.maxHp,dodge)
    steer(r)
    r.events.length=0
    step(r,60)
    const hit=r.events.find(e=>e.type==='hit'&&!e.crit)
    assert.equal(hit.value,r.power*(dodge ? 2 : 1))
    step(r,90)
    assert.equal(r.vulnerable,false)
  }
})

test('Save data rejects broken progression and locked selections', () => {
  const fresh = readSave(null)
  assert.deepEqual(readSave('{'), fresh)
  const corrupt = {gold:-10, ranks:[0,0,999], active:1, stars:[0,3,1], stage:2}
  assert.deepEqual(readSave(JSON.stringify(corrupt)), fresh)
  fresh.gold = 100000
  assert.equal(invest(fresh, 0), false)
  assert.equal(invest(fresh, 2), false)
  assert.deepEqual(fresh.ranks, [0,1,0])
  assert.equal(fresh.gold, 100000)
  assert.equal(fresh.active, 1)
  fresh.gold = trainPrice(1)-1
  assert.equal(invest(fresh, 1), false)
  assert.equal(maxRank, 20)
  for (let rank=1; rank<maxRank; rank++) {
    fresh.gold = trainPrice(rank)
    assert.ok(invest(fresh, 1))
    assert.equal(fresh.active, 1)
    assert.equal(fresh.ranks[1], rank+1)
    assert.equal(fresh.gold, 0)
    const r = new Run(0,1,rank+1)
    assert.equal(r.maxHp, heroes[1].hp+8*rank)
    assert.ok(Math.abs(r.power-heroes[1].power*(1+.08*rank)) < 1e-8)
  }
  fresh.gold = 100000
  assert.equal(invest(fresh, 1), false)
  assert.deepEqual(readSave(JSON.stringify(fresh)), fresh)
})

test('Rewards are paid once, preserve records on defeat and grant the clear bonus only once', () => {
  const save = readSave(null)
  const first = road()
  assert.equal(settle(save, first), 0)
  first.status = 'won'
  first.hp = first.maxHp/2
  first.kills = first.course.goal
  const reward = settle(save, first)
  assert.ok(reward > 0)
  assert.equal(first.gainedStars, 3)
  assert.equal(save.stars[0], 3)
  assert.equal(starCount(save), 3)
  assert.equal(save.stage, 1)
  settle(save, first)
  assert.equal(save.gold, reward)
  const retry = road()
  retry.status = 'lost'
  retry.gold = 8
  assert.equal(settle(save, retry), 8)
  assert.equal(save.best[0], first.kills)
  assert.equal(save.stars[0], 3)
  const again = road()
  again.status = 'won'
  assert.ok(settle(save, again) < reward)
  assert.equal(again.gainedStars, 0)
  assert.equal(starCount(save), 3)
})

// Follow the lane shown by the HUD and train between stages using only earnings.
test('One continuous first-clear campaign lasts at least two hours and survives reloads', () => {
  let save = readSave(null)
  let seconds = 0
  assert.equal(stages.length, 48)
  assert.equal(new Set(stages.map(s=>s.name)).size, stages.length)
  assert.deepEqual(stages[0].route, [-1,0,1,0,-1,0,1])
  for (let i=0; i<stages.length; i++) {
    assert.equal(save.stage, i)
    const course = stages[i]
    assert.equal(course.chapter, Math.floor(i/6))
    assert.equal(course.waves, 6)
    assert.equal(course.route.length, course.waves+1)
    for (const [j,lane] of course.route.entries()) {
      assert.ok([-1,0,1].includes(lane))
      if (j) assert.ok(Math.abs(lane-course.route[j-1]) <= 1)
    }
    let seed = 23+i
    const rng = () => (seed = Math.imul(seed,1664525) + 1013904223 >>> 0) / 2**32
    const r = new Run(i, save.active, save.ranks[save.active], rng, save.ranks, starCount(save))
    const waves = new Set()
    for (let f=0; f<frameLimit(course) && r.status==='running'; f++) {
      if (f%15===0) steer(r)
      step(r)
      waves.add(r.wave)
      if (r.gate) {
        const expected = r.wave === 3 ? (i === 30 ? 0 : i === 36 ? 2 : -1) : -1
        assert.equal(r.rescueTarget, expected, course.name+' / '+r.wave)
      }
      if (r.boss) assert.equal(r.enemies.length, 1)
      r.events.length = 0
    }
    assert.equal(r.status, 'won', course.name)
    assert.deepEqual([...waves], [1,2,3,4,5,6,7])
    assert.ok(r.gatePower>0 && r.gateRate>0)
    seconds += r.time
    settle(save, r)
    while (save.ranks[1] < maxRank && save.gold >= trainPrice(save.ranks[1])) {
      assert.ok(invest(save, 1))
    }
    save = readSave(JSON.stringify(save))
    assert.equal(!!save.ranks[0], i>=30)
    assert.equal(!!save.ranks[2], i>=36)
  }
  assert.ok(seconds >= 120*60, String(seconds))
  assert.ok(save.stars.every(Boolean))
  assert.equal(save.stage, stages.length-1)
  for (const hero of [0,2]) {
    const rank = save.ranks[hero]
    assert.ok(invest(save, hero))
    save = readSave(JSON.stringify(save))
    assert.equal(save.active, hero)
    assert.equal(save.ranks[hero], rank+1)
  }
})


test('Opening drive is quiet and steerable on every stage',()=>{
  for(let stage=0;stage<stages.length;stage++){
    const r=new Run(stage,0,1)
    r.move(1)
    step(r,cruiseSeconds*60-1)
    assert.equal(r.lane,0)
    assert.equal(r.phase,'cruise')
    assert.ok(r.distance>37)
    assert.equal(r.serial,0)
    assert.equal(r.shots,0)
    assert.equal(r.warning,null)
    step(r)
    assert.equal(r.phase,'gate')
    assert.equal(r.gate.lane,-1)
    assert.equal(r.gate.z,-contact-gateSeconds*r.course.speed)
    assert.equal(r.enemies.length,0)
    step(r,gateSeconds*60)
    assert.equal(r.phase,'combat')
    assert.equal(r.gate,undefined)
    assert.equal(r.shots,0)
    assert.equal(r.hp,r.maxHp)
    assert.ok(r.enemies.length>0)
    assert.ok(r.enemies.every(e=>e.lane===-1))
  }
})

test('Each rider shoots through zero, with no bonus until the truck passes the gate',()=>{
  for(let i=0;i<heroes.length;i++){
    const r=road(i)
    step(r,cruiseSeconds*60)
    assert.equal(r.gate.value,-12)
    step(r,gateSeconds*60-1)
    const hits=r.events.filter(e=>e.type==='gateHit')
    assert.equal(hits.length,r.shots)
    assert.ok(hits.every((e,j)=>e.value===-12+(j+1)*heroes[i].gateStep))
    assert.ok(hits.every(e=>e.x===-spacing && e.z>=-26 && e.z < -contact))
    assert.ok(hits.some(e=>e.value===0))
    assert.deepEqual(hits.filter(e=>e.flipped).map(e=>e.value),[heroes[i].gateStep])
    const value=r.gate.value
    assert.ok(value>0)
    assert.equal(r.power,heroes[i].power)
    assert.equal(r.gatePower,0)
    step(r)
    assert.deepEqual(r.events.at(-1),{type:'gatePass',kind:'power',value,collected:true})
    assert.equal(r.gatePower,value)
    assert.equal(r.power,heroes[i].power*(1+value/100))
    assert.equal(r.gateRate,0)
    assert.equal(r.kills+r.gold,0)
  }
})

test('Every rider can stack six gates without cards and finish each stage',()=>{
  for(let hero=0;hero<heroes.length;hero++) for(let stage=0;stage<stages.length;stage++){
    const r=new Run(stage,hero,stages[stage].recommend,()=>.5,undefined,stage*2)
    const {power,rate}=r
    const gains={power:0,rate:0}
    let passes=0
    for(let f=0;f<frameLimit(r.course) && r.status==='running';f++){
      steer(r)
      step(r)
      for(const e of r.events){
        if(e.type==='gateHit'){
          assert.equal(r.gate.flash,1)
          assert.ok(r.sinceShot<=.012)
        }
        if(e.type==='gatePass'){
          assert.ok(e.collected && e.value>0,r.hero.name+' / '+r.course.name+' / '+r.wave)
          gains[e.kind]+=e.value
          passes++
        }
      }
      r.events.length=0
    }
    assert.equal(r.status,'won',r.hero.name+' / '+r.course.name)
    assert.equal(passes,r.course.waves)
    assert.equal(r.gatePower,gains.power)
    assert.equal(r.gateRate,gains.rate)
    assert.ok(Math.abs(r.power-power*(1+r.gatePower/100))<1e-8)
    assert.ok(Math.abs(r.rate-rate*(1+r.gateRate/100))<1e-8)
  }
})

test('Leaving a positive gate forfeits it and stops fire immediately',()=>{
  const r=road()
  step(r,cruiseSeconds*60+150)
  assert.ok(r.gate.value>0)
  r.move(1)
  step(r,40)
  const value=r.gate.value
  const shots=r.shots
  step(r,gateSeconds*60-190)
  assert.equal(r.shots,shots)
  assert.equal(r.gatePower,0)
  assert.deepEqual(r.events.at(-1),{type:'gatePass',kind:'power',value,collected:false})
})

test('Entering late pays the remaining negative value once, with shield and zero respected',()=>{
  for(const [value,shield,damage] of [[-18,0,12],[-4,0,4],[-8,1,0],[0,0,0]]){
    const r=road()
    step(r,(cruiseSeconds+gateSeconds)*60-1)
    r.gate.value=value
    r.shield=shield
    step(r,10)
    assert.equal(r.hp,r.maxHp-damage)
    assert.equal(r.shield,0)
    assert.equal(r.gatePower,0)
    assert.equal(r.power,r.hero.power)
    assert.deepEqual(r.events.filter(e=>e.type==='gatePass'),
      [{type:'gatePass',kind:'power',value,collected:true}])
  }
})

test('Each pack clears before a five-item trail and the next wave uses the trail lane',()=>{
  for(let stage=0;stage<stages.length;stage++){
    const {waves,route,goal,gates,packs}=stages[stage]
    const sequence=['cruise'], itinerary=[route[0]]
    for(let i=0;i<waves;i++){
      sequence.push('gate','combat','supply')
      itinerary.push(route[i],route[i],route[i+1])
    }
    sequence.push('boss')
    itinerary.push(route.at(-1))
    const expected=packs.map(groups=>groups.flat())
    assert.ok(expected.flat().length+1>=goal)
    for(const follow of [true,false]){
      // Check the raw gate values on the no-fire run and use the campaign's
      // two-star progression on the run that fights each pack.
      const r=new Run(stage,0,maxRank,()=>.4,undefined,follow ? stage*2 : 0)
      const phases=[],lanes=[],collected=[]
      const spawns=Array.from({length:waves},()=>[])
      const seen=new Set()
      for(let frame=0;frame<frameLimit(r.course)&&!r.boss&&r.status==='running';frame++){
        if(frame%30===0){
          // A fork is a real target now. To test a miss, steer to the only
          // unoccupied lane rather than accidentally taking the tactical exit.
          const target=follow?r.targetLane:[0,-1,1].find(l=>l!==r.targetLane && l!==r.fork?.lane)
          steer(r,target)
        }
        step(r)
        assert.equal(r.warning,null)
        if(phases.at(-1)!==r.phase){
          phases.push(r.phase)
          lanes.push(r.targetLane)
          if(r.phase==='gate'){
            if(!follow)assert.equal(r.gate.value,gates[r.wave-1].value)
            assert.equal(r.gate.kind,gates[r.wave-1].kind)
            if(stage===0&&r.wave<=3){
              assert.equal(r.gate.value,[-12,-18,-24][r.wave-1])
              assert.equal(r.gate.kind,r.wave===2?'rate':'power')
            }
          }
          if(r.phase==='supply'){
            assert.equal(r.gifts.length,trailLength)
            assert.equal(r.enemies.length,0)
          }
        }
        if(r.gate){
          assert.equal(r.gate.lane,r.targetLane)
          assert.equal(r.gifts.length+r.enemies.length,0)
          assert.equal(r.waveTime,0)
        }
        for(const actor of [...r.gifts,...r.enemies])assert.equal(actor.lane,r.targetLane)
        for(const e of r.enemies)if(!seen.has(e.id)&&!e.boss){
          seen.add(e.id)
          spawns[r.wave-1].push(e.kind)
        }
        for(const e of r.events)if(e.type==='gift')collected.push(e.note)
        r.events.length=0
      }
      assert.deepEqual(phases,sequence,r.course.name)
      assert.deepEqual(lanes,itinerary)
      assert.deepEqual(spawns,expected)
      if(follow)assert.deepEqual(collected,Array.from({length:waves*trailLength},(_,i)=>i%trailLength))
    }
  }
})

test('Old purchases, training, stars and selected riders survive the campaign upgrade',()=>{
  const save=readSave(null)
  assert.equal(save.active,1)
  const old=readSave(JSON.stringify({convoy:true,active:1,ranks:[0,4,3],gold:100}))
  assert.equal(old.active,0)
  assert.deepEqual(old.ranks,[1,4,3])
  assert.equal(old.gold,100)
  const recent=readSave(JSON.stringify({active:2,ranks:[6,4,3],gold:999,stage:2,stars:[3,2,1],best:[40,50,60]}))
  assert.equal(recent.active,2)
  assert.deepEqual(recent.ranks,[6,4,3])
  assert.equal(recent.gold,999)
  assert.equal(recent.stage,2)
  assert.equal(recent.stars.length,48)
  assert.deepEqual(recent.stars.slice(0,3),[3,2,1])
  assert.deepEqual(recent.best.slice(0,3),[40,50,60])
  assert.ok(recent.stars.slice(3).every(n=>n===0))
  assert.equal(starCount(recent),6)
})

function driveToGate(r,wave) {
  for (let f=0;f<frameLimit(r.course) && r.status==='running';f++) {
    if(r.gate && r.wave===wave) return
    steer(r)
    step(r)
    r.events.length=0
  }
  assert.fail('Missing gate '+wave+' on '+r.course.name)
}

test('Team upgrades activate at their advertised star thresholds',()=>{
  assert.deepEqual(garage.map(g=>g.stars),[6,15,30,48,66,84,108,126])
  const run=stars=>new Run(0,0,1,()=>.5,undefined,stars)
  for(const stars of [5,6,125,126]){
    assert.equal(run(stars).shield,stars<6 ? 0 : stars<126 ? 1 : 2)
  }
  for(const stars of [14,15]){
    const r=run(stars)
    r.hp=10
    r.gifts.push({id:++r.serial,z:-contact-.05,kind:'heal',lane:r.lane})
    step(r)
    assert.equal(r.hp,stars===14 ? 34 : 42)
  }
  for(const stars of [29,30,83,84]){
    const r=run(stars)
    driveToGate(r,1)
    assert.equal(r.gate.value,stars<30 ? -12 : stars<84 ? -9 : -6)
  }
  for(const stars of [47,48]){
    const r=run(stars)
    r.shield=0
    r.spawn(r.lane,0,contact+.05)
    step(r)
    assert.equal(r.maxHp-r.hp,stars===47 ? 10 : 6)
  }
  for(const stars of [107,108]){
    const r=run(stars)
    r.spawn(r.lane,2,11,true)
    step(r)
    assert.equal(r.events[0].value,Math.round(r.power*(stars===107 ? 1 : 1.12)))
  }
})

test('66 stars reward every third consecutive blue gate, a neutral gate breaks the streak',()=>{
  for(const [stars,miss,bonuses] of [[65,0,[]],[66,0,[3,6]],[66,2,[5]]]){
    const r=new Run(0,0,maxRank,()=>.5,undefined,stars)
    const rewarded=[]
    for(let wave=1;wave<=6;wave++){
      driveToGate(r,wave)
      const start=r.gate.value
      step(r,gateSeconds*60-1)
      const hits=r.events.filter(e=>e.type==='gateHit')
      const bonus=r.gate.value-start-hits.length*r.hero.gateStep
      if(bonus){
        assert.equal(bonus,6)
        rewarded.push(wave)
      }
      if(wave===miss)r.gate.value=0
      step(r)
    }
    assert.deepEqual(rewarded,bonuses)
  }
})

test('If both contacts are still missing, gates three and five can rescue both',()=>{
  const r=new Run(36,0,20,()=>.5,[20,0,0],72)
  driveToGate(r,3)
  assert.equal(r.rescueTarget,2)
  driveToGate(r,5)
  assert.deepEqual(r.ranks,[20,0,18])
  assert.equal(r.rescueTarget,1)
  step(r,gateSeconds*60)
  assert.deepEqual(r.ranks,[20,18,18])
  assert.equal(r.hero.id,'rose')
})

test('Crossing a blue rescue gate grants catch-up ranks without changing the gunner',()=>{
  for(const [stage,id,ranks] of [[30,1,[20,0,0]],[36,2,[17,20,0]]]){
    const r=new Run(stage,0,ranks[0],()=>.5,ranks,stage*2)
    driveToGate(r,3)
    assert.equal(r.rescueTarget,id)
    step(r,gateSeconds*60-1)
    assert.ok(r.gate.value>0)
    assert.deepEqual(r.ranks,ranks)
    step(r)
    assert.equal(r.ranks[id],18)
    assert.equal(r.hero.id,'rose')
    assert.equal(r.rank,ranks[0])
    driveToGate(r,5)
    assert.equal(r.rescueTarget,-1)
    r.status='lost'
    const save=readSave(null)
    save.ranks=ranks
    settle(save,r)
    assert.deepEqual(readSave(JSON.stringify(save)).ranks,r.ranks)
  }
})

test('Bypassed blue and nonpositive rescue gates retry on gate five and in later stages',()=>{
  for(const [stage,id,ranks] of [[30,1,[20,0,0]],[36,2,[20,20,0]]]){
    const r=new Run(stage,0,20,()=>.5,ranks,stage*2)
    driveToGate(r,3)
    assert.equal(r.rescueTarget,id)
    step(r,gateSeconds*60-45)
    assert.ok(r.gate.value>0)
    steer(r,r.lane===0 ? -1 : 0)
    step(r,45)
    assert.deepEqual(r.ranks,ranks)
    driveToGate(r,4)
    assert.equal(r.rescueTarget,-1)
    driveToGate(r,5)
    assert.equal(r.rescueTarget,id)
    step(r,gateSeconds*60-1)
    r.gate.value=id===1 ? 0 : -1
    step(r)
    assert.deepEqual(r.ranks,ranks)
    const next=new Run(stage+1,0,20,()=>.5,r.ranks,stage*2)
    driveToGate(next,3)
    assert.equal(next.rescueTarget,id)
    step(next,gateSeconds*60)
    assert.equal(next.ranks[id],18)
  }
})
