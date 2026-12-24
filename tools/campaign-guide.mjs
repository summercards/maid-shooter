// Generate a standalone design/tryout companion from the production game.
// Only its isolated iframe gets a pre-stage profile. Never write a playtest
// shortcut into the production script, the Android package or a user's save.
import { readFileSync, writeFileSync } from 'node:fs'
import { simulate } from './campaign-report.mjs'
import { heroes, garage, cruiseSeconds, gateSeconds, supplySeconds } from '../src/game.ts'
import { bosses } from '../src/campaign.ts'
import { bounty, capacity, cleared, forkLane, forkMod, hazard, loadPreset, modNames, parts, used } from '../src/tactics.ts'
import assert from 'node:assert/strict'
const file=path=>readFileSync(path,'utf8')
const story = [
  '琥珀一枪打掉扒车的僵尸，却发现司机从上车起就在偷瞄她。先把车开稳，冲出眼前的尸群。',
  '一张双人早餐券把目的地定在桥对岸。快跑者开始成群出现，先用攻速门铺开火力。',
  '同一张泳装广告牌看了三遍，第四遍旁边多了头巨人。重甲挡路，躲开冲锋就能打它的背。',
  '司机想趁黑牵手，先摸上他脖子的却是僵尸。首领会连续冲两次，两次之间只来得及挪一格。',
  '整座港区都暗了，数字门每次变蓝，车载电台就响起一段店里的催单铃。用连续火力对付狂暴巨人。',
  '听懂铃声才知道萝丝被困在电台。第 31 关第 3 道门出现她的头像，打正后同道穿过，第 5 道门还能补救。',
  '罗莎莉娅在水里用桌号报坐标。第 37 关第 3 道门接她上车。重甲夹着快跑者，下一关试试她的穿透。',
  '早餐店的招牌亮起来了。末日车长半血后连冲，躲开后有短暂的双倍伤害。到店时谁在车上，决定最后的对白。',
]
const sim=simulate()
assert.equal(sim.length,48)
assert.ok(sim.every(x=>x.result && x.initial.length===6 && x.profile.stage===x.id-1))
// Derive unlock dates, available equipment and neighboring gates from the
// same profiles & rules as the game. A preview always starts before the stage.
const rows=sim.map(({id,course:c,profile,seconds,total,income,doors,initial,kills,dodges,changes,boss})=>{
  const stage=id-1
  const preset=loadPreset(profile)
  const power=capacity(profile)
  const passed=cleared(profile)
  assert.equal(passed,stage)
  assert.ok(used({...profile,loadout:preset})<=power)
  assert.ok(preset.every((id,slot)=>!id || parts.some(p=>p.id===id && p.slot===slot && p.at<=passed)))
  const forks=c.gates.map((_,j)=>{
    const mod=forkMod(stage,j+1)
    return mod ? {mod,lane:forkLane(c.route,j+1)} : null
  })
  return {
    id,name:c.name,chapter:c.chapter,title:c.title,focus:c.focus,boss:c.boss,hp:c.bossHP,pattern:bosses[c.style],
    warning:c.warningTime,rank:c.recommend,route:c.route,combat:c.duration-supplySeconds,goal:c.goal,
    packs:c.packs.map(w=>w.flat().length),gates:c.gates.map(g=>g.kind==='power'?'火':'速'),
    profile,seconds,total,income,doors,initial,kills,dodges,changes,bossTime:boss,
    preset,power,passed,forks,hazard:hazard(stage),bounty:bounty(stage),
  }
})
const version=JSON.parse(file('package.json')).version.replace(/\.0$/,'')
// These bookmarks teach combinations without granting unearned parts.
const examples=[
  {stage:3,name:'爆破回血',loadout:['split','','primer'],tip:'第 2、4 波选爆破门。让分裂弹削弱后排，靠起爆器的溅射次数修复耐久。'},
  {stage:15,name:'碎冰增伤',loadout:['cryo','','shatter'],tip:'冷冻弹先冻住对手。第 6 波穿过标记门，首领战每 4 击引爆标记，再触发碎冰器。'},
  {stage:40,name:'电弧弹射',loadout:['arc','coil','tracker'],tip:'追踪器开局就有标记。每 3 击触发电弧，清掉后排后，多余的电弧会打回首领身上。'},
  {stage:48,name:'三相暴击',loadout:['split','coil','triad'],tip:'第 2、4、6 波都走战术门，凑齐三种战术，让最后一波和首领战的每一发都暴击。'},
]
for(const {stage,loadout} of examples){
  const row=rows[stage-1]
  assert.ok(used({...row.profile,loadout})<=row.power)
  assert.ok(loadout.every((id,slot)=>!id||parts.some(p=>p.id===id && p.slot===slot && p.at<=row.passed)))
}
const data={story,rows,garage,parts,modNames,examples,cruiseSeconds,gateSeconds,supplySeconds,faces:[heroes[1],heroes[0],heroes[2]].map(({id,name})=>({
  name,src:'data:image/webp;base64,'+readFileSync('public/riders/'+id+'-face.webp').toString('base64'),
}))}
const game=file('dist/女仆射击.html')
assert.equal(game.split('<script type="module">').length,2)
const html=file('tools/guide.html').replaceAll('/*VERSION*/',version)
  .replace('/*DATA*/',()=>JSON.stringify(data))
  .replace('/*GAME*/',()=>JSON.stringify(game).replaceAll('<','\\u003c'))
writeFileSync('dist/女仆射击-战役手册.html',html)
console.log('dist/女仆射击-战役手册.html')
