import test from 'node:test'
import assert from 'node:assert/strict'
import {Run, contact, cruiseSeconds, gateSeconds, trailLength} from '../src/game.ts'
import {exchange} from '../src/dialogue.ts'

const dt=1/60
const fresh=()=>new Run(0,0,1,()=>.5)
function drive(r,lane=r.targetLane){
  if(lane!==r.destination)r.move(Math.sign(lane-r.destination))
  r.events.length=0
  r.step(dt)
}
function near(actual,expected,tolerance=1e-6){
  assert.ok(Math.abs(actual-expected)<=tolerance,`${actual} expected near ${expected}`)
}

test('The opening keeps the original six bubbles and six seconds of clear road',()=>{
  const r=fresh()
  assert.deepEqual(exchange(new Run(0,1,1,()=>.5)),exchange(r))
  assert.deepEqual(exchange(r).map(line=>line.replace(/<[^>]+>/g,'')),[
    '后面那只僵尸！爪子离她的腿远点！',
    '砰！解决了。你盯着后视镜看多久了？',
    '僵尸？才两秒。你的腿？从上车起。',
    '色狼！眼睛朝前！把车对准红门！',
    '坐稳了，油门到底！咱们冲出僵尸群！',
    '我把负数打成正数，你就穿过蓝门！',
  ])
  assert.equal(cruiseSeconds,6)
  for(let frame=0;frame<360;frame++){
    assert.equal(r.phase,'cruise')
    assert.equal(r.incoming.length+r.enemies.length,0)
    assert.equal(r.shots+r.gold+r.items,0)
    assert.equal(r.events.length,0)
    drive(r)
  }
  assert.equal(r.phase,'gate')
  assert.equal(r.gate.value,-12)
  near(-r.gate.z,contact+gateSeconds*r.course.speed)
  for(let frame=0;frame<Math.round(gateSeconds/dt);frame++){
    assert.equal(r.phase,'gate')
    assert.equal(r.enemies.length,0)
    assert.equal(r.kills+r.gold+r.items+r.scratches,0)
    assert.ok(!r.events.some(e=>e.type==='hit'))
    drive(r)
  }
  near(r.time,cruiseSeconds+gateSeconds)
  assert.equal(r.blueCount,1)
  assert.ok(r.enemies.length>0)
})

test('Incoming actors, including the boss, keep their identity and approach continuously into combat',()=>{
  // Include fast runners, late waves, a frost route and a mid-gate lane change.
  for(const stage of [0,8,18,47]){
    const r=new Run(stage,0,20,()=>.32,undefined,135,{hard:true,loadout:['split','coil','echo']})
    const approaching=new Map(),seen=new Set()
    const count=r.course.packs.flat(2).length
    let engaged=0
    for(let frame=0;frame<60*220&&!r.boss;frame++){
      drive(r,r.fork && r.fork.z>-25?r.fork.lane:r.targetLane)
      for(const e of r.incoming){
        const prev=approaching.get(e.id)
        assert.ok(!r.enemies.includes(e))
        assert.equal(e.hp,e.max)
        assert.ok(e.z<-26)
        if(prev){
          assert.equal(e,prev.actor)
          assert.ok(e.z>=prev.z && e.z-prev.z<.26)
          assert.ok(Math.abs(e.x-prev.x)<=4.5*dt+1e-6)
          assert.ok(e.arrival>=prev.fade && e.arrival<=1)
        }else{
          assert.ok(!seen.has(e.id))
          seen.add(e.id)
          assert.ok(-e.z>=69 && e.arrival<.1)
          if(e.boss)near(-e.z,72,.2)
        }
        if(e.boss){
          assert.equal(r.phase,'supply')
          assert.equal(r.bossTimer,0)
          assert.equal(r.warning,null)
          assert.equal(r.upcomingGates(),undefined)
        }
        approaching.set(e.id,{actor:e,x:e.x,z:e.z,fade:e.arrival,since:prev?.since??r.time})
      }
      for(const e of r.enemies){
        const prev=approaching.get(e.id)
        if(!prev)continue
        assert.equal(e,prev.actor)
        assert.equal(e.lane,r.targetLane)
        assert.equal(prev.fade,1)
        assert.ok(r.time-prev.since>=3.7)
        // The promotion tick can include the first active movement step.
        assert.ok(e.z>=prev.z && e.z-prev.z<=2*dt*1.35*e.speed+1e-6)
        assert.ok(Math.abs(e.x-prev.x)<=2*dt*4.5+1e-6)
        if(e.boss)assert.equal(e,r.boss)
        approaching.delete(e.id)
        engaged++
      }
      for(const event of r.events)if(event.type==='hit'){
        assert.ok(!approaching.has(event.id))
        assert.ok(event.z>=-26)
      }
    }
    assert.ok(r.boss)
    assert.equal(engaged,count+1)
    assert.equal(approaching.size,0)
    assert.equal(r.incoming.length,0)
  }
})

test('Distant gates and supply trails fade in, remain inert and join their actual lane and position',()=>{
  // The coil changes the next gate value on the fifth pickup. Stage 31
  // also includes both a rescue portrait and the interference penalty.
  for(const stage of [0,18,30]){
    const r=new Run(stage,0,20,()=>.5,[20,0,0],90,{hard:true,loadout:['','coil','']})
    const stride=r.course.speed*dt
    let gate,gifts,doors=0,trails=0,forks=0,firstRescue=false
    for(let f=0;f<60*220&&!r.boss;f++){
      drive(r)
      const g=r.upcomingGates(),p=r.upcomingGifts()
      if(g){
        assert.ok(['cruise','supply'].includes(r.phase))
        assert.equal(r.gate,undefined)
        assert.equal(r.fork,undefined)
        assert.ok(!r.events.some(e=>['gateHit','gatePass'].includes(e.type)))
        if(g.rescueTarget>=0){
          assert.equal(r.ranks[g.rescueTarget],0)
          firstRescue=true
        }
      }
      if(p){
        assert.equal(r.phase,'combat')
        assert.equal(r.gifts.length,0)
        assert.ok(!r.events.some(e=>e.type==='gift'))
      }
      for(const [current,last,z,far] of [[g,gate,g?.gate.z,58.88],[p,gifts,p?.z,44.21]]){
        if(!current)continue
        if(!last){
          near(-z,far,stride+1e-6)
          assert.ok(current.fade>=0 && current.fade<.01)
        }else{
          near(z-(last.gate?.z??last.z),stride)
          assert.ok(current.fade>=last.fade && current.fade-last.fade<.03)
        }
      }
      if(gate&&!g){
        assert.ok(r.gate)
        assert.equal(gate.fade,1)
        assert.equal(gate.rescueTarget,r.rescueTarget)
        assert.equal(Boolean(gate.fork),Boolean(r.fork))
        for(const [upcoming,live] of [[gate.gate,r.gate],[gate.fork,r.fork]]){
          if(!upcoming)continue
          near(live.z,upcoming.z,stride+1e-6)
          assert.deepEqual({...upcoming,z:live.z},live)
        }
        if(r.fork)forks++
        doors++
      }
      if(gifts&&!p){
        assert.equal(gifts.fade,1)
        assert.equal(r.gifts.length,trailLength)
        r.gifts.forEach((item,i)=>{
          near(item.z,gifts.z-i*4.5,2*stride+1e-6)
          assert.equal(item.kind,i===2?gifts.middle:'coin')
          assert.equal(item.lane,gifts.lane)
        })
        trails++
      }
      gate=g
      gifts=p
    }
    assert.equal(doors,6)
    assert.equal(trails,6)
    assert.equal(forks,stage===0?0:3)
    assert.equal(firstRescue,stage===30)
    assert.equal(r.items,6*trailLength)
  }
})

test('The radio names the missing rider for both new and original rosters',()=>{
  for (const [hero,name] of [[1,'萝丝'],[0,'琥珀']]){
    const lines=exchange(new Run(30,hero,18,()=>.5))
    assert.ok(lines[0].includes(name))
    assert.ok(lines.at(-1).includes(name))
  }
})
