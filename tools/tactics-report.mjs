// Drive the entire hard campaign as one new save. Never seed or skip a level.
import assert from 'node:assert/strict'
import { simulate } from './campaign-report.mjs'
import { Run,readSave,starCount,settle,invest,stages } from '../src/game.ts'
import { capacity,hazard,loadPreset,medals,used } from '../src/tactics.ts'

export function drive(save,choose,delay=24,seed=1248){
  const random=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32
  const run=new Run(save.stage,save.active,save.ranks[save.active],random,save.ranks,starCount(save),save)
  let reaction=0,moves=0
  const route=[]
  for(let f=0;f<60*240 && run.status==='running';f++){
    const target=run.fork && choose(run) ? run.fork.lane : run.targetLane
    if(run.destination!==target){
      if(++reaction>=delay){
        run.move(Math.sign(target-run.destination))
        moves++
        reaction=0
      }
    }else reaction=0
    run.step(1/60)
    for(const e of run.events){
      if(e.type==='gatePass')route.push(e.collected&&e.value>0 ? (e.mod?.slice(0,1)??'+') : '-')
    }
    run.events.length=0
  }
  assert.notEqual(run.status,'running')
  return {run,moves,route:route.join('')}
}
export function objectiveRoute(r){
  const key=hazard(r.stage).key
  const mod=r.fork.mod
  if(['venture','full','stack','pair','combo'].includes(key))return true
  if(['blast','ice','mark'].includes(key))return mod===(key==='ice'?'frost':key)
  return mod==='mark'
}
export function hardCampaign(seed=1248){
  let save=readSave(null)
  save.hard=true
  save.quick=true
  const rows=[]
  for(const [stage,course] of stages.entries()){
    assert.equal(save.stage,stage)
    save.loadout=loadPreset(save)
    assert.ok(used(save)<=capacity(save))
    const {run,moves,route}=drive(save,objectiveRoute,24,seed+stage)
    const income=settle(save,run)
    rows.push({stage:stage+1,course:course.name,lv:run.rank,loadout:save.loadout.join('/'),power:capacity(save),route,moves,
      goal:hazard(stage).goal,passed:run.contractMet,won:run.status==='won',hp:run.hp,mark:run.markCount,
      hits:run.splashCount,ice:run.freezeCount,time:run.time,boss:run.bossTimer,medals:medals(save),income})
    if(!run.stars)break
    while(invest(save,save.active)){ /* train the starter with actual earnings */ }
    save=readSave(JSON.stringify(save))
  }
  return rows
}
// Each pair starts with an identical pre-stage normal profile. Keep skills,
// permanent upgrades, equipment budget, reaction time and random seed fixed.
// A control need not pass a level to attempt the next independent sample.
export function compareRoutes(){
  const samples=simulate()
  assert.equal(samples.length,48)
  const trials=[
    ['空槽 · 主门',false,()=>false],
    ['推荐 · 主门',true,()=>false],
    ['推荐 · 全选战术门',true,()=>true],
    ['推荐 · 看目标选门',true,objectiveRoute],
  ]
  return trials.map(([route,preset,choose])=>{
    const results=samples.map(({profile})=>{
      const loadout=preset?loadPreset(profile):profile.loadout
      const {run}=drive({...profile,hard:true,loadout},choose)
      return run
    })
    const wins=results.filter(r=>r.stars)
    return {route,wins:wins.length,medals:wins.filter(r=>r.contractMet).length,
      perfect:wins.filter(r=>!r.scratches).length,
      bossSeconds:wins.length ? +(wins.reduce((n,r)=>n+r.bossTimer,0)/wins.length).toFixed(2):null}
  })
}
if(import.meta.main){
  const rows=hardCampaign()
  let elapsed=0
  for(const row of rows){
    elapsed+=row.time
    console.log(row.stage,row.course,'LV.'+row.lv,row.loadout,row.route,row.goal,row.passed?'✓':'×',row.boss.toFixed(1)+'s',(elapsed/60).toFixed(1)+'min')
  }
  console.log(rows.at(-1).medals,'medals in',elapsed.toFixed(1),'s')
  assert.equal(rows.length,48)
  assert.ok(rows.every(x=>x.passed))
  assert.ok(elapsed>=7200)
  console.log('Loadouts',new Set(rows.map(r=>r.loadout)).size,'Steering inputs',rows.reduce((s,r)=>s+r.moves,0))
  const controls=compareRoutes()
  console.table(controls)
  assert.equal(controls.at(-1).medals,48)
}
