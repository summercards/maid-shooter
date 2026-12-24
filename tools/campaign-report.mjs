// Run the real 60 Hz simulation with delayed steering and one local profile.
// Usage: node --experimental-strip-types tools/campaign-report.mjs
import { Run, readSave, settle, stages, invest, starCount } from '../src/game.ts'
import assert from 'node:assert/strict'

export function simulate({swap=false, skip=0, delay=24, hero, training=true}={}) {
  const save = readSave(null)
  let seed = 4521
  const rng = () => (seed = Math.imul(seed,1664525) + 1013904223 >>> 0) / 2**32
  const rows = []
  let total = 0
  for (const [i,course] of stages.entries()) {
    const current = hero ?? save.active
    const rank = hero==null ? save.ranks[current] : course.recommend
    const stars = hero==null ? starCount(save) : i*2
    const profile=structuredClone(save)
    const r = new Run(i,current,rank,rng,hero==null?save.ranks:undefined,stars)
    let wait = 0, changes = 0, dodges = 0, collisions = 0
    const rescue = [], doors = [], initial=[]
    for (let tick=0; tick<60*230 && r.status==='running'; tick++) {
      const target = r.wave===skip && !r.boss && !['combat','supply'].includes(r.phase)
        ? (r.targetLane===0?1:0) : r.targetLane
      if(target!==r.destination){
        if(++wait>=delay) {
          r.move(Math.sign(target-r.destination))
          changes++
          wait=0
        }
      }else wait=0
      r.step(1/60)
      if(r.gate && initial.length<r.wave)initial.push(r.gate.value)
      for(const e of r.events){
        if(e.type==='gatePass'){
          doors.push(e.collected?e.value:null)
          if(e.collected && e.value>0 && r.rescueTarget>=0) rescue.push([r.rescueTarget,total+r.time])
        }
        if(e.type==='alert')dodges++
        if(e.type==='hurt'||e.type==='break')collisions++
      }
      r.events.length = 0
    }
    const income = settle(save,r)
    total+=r.time
    if(swap && rescue.length) save.active = rescue.at(-1)[0]
    if(training) while(invest(save,save.active)) { /* train to budget */ }
    rows.push({id:i+1,profile,initial,course,hero:r.hero.name,rank,stars,hp:r.hp,max:r.maxHp,collisions,changes,dodges,
      seconds:r.time,total,rescue,doors,kills:r.kills,boss:r.bossTimer,result:r.stars,income,balance:save.gold})
    if(!r.stars && hero==null)break
  }
  return rows
}
if(import.meta.main){
  const rows = simulate({swap:process.argv.includes('--swap')})
  const time = s=>Math.floor(s/60)+'分'+String(Math.floor(s%60)).padStart(2,'0')+'秒'
  for(const r of rows){
    console.log(r.id, r.course.name, r.hero, 'LV.'+r.rank, r.result+'★',r.hp+'/'+r.max, r.kills+'/'+r.course.goal, r.doors.join('/'), r.collisions+'撞',r.dodges+'闪',r.boss.toFixed(1)+'秒',r.income+'金',time(r.total))
    for(const [id,t] of r.rescue)console.log('  队员',id,'加入',time(t))
  }
  assert.equal(rows.length,stages.length)
  assert.ok(rows.every(r=>r.result>0))
  assert.ok(rows.at(-1).total>=7200)
}
