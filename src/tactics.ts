import type { Profile } from './game.ts'

export const modNames = { blast:'爆破', frost:'冰冻', mark:'标记' }
export type Mod = keyof typeof modNames
export const modEffect = { blast:'击杀溅射', frost:'减速并延长预警', mark:'每四击引爆' }
const mods: Mod[]=['blast','frost','mark']

// The first decision lasts an entire wave. The next supply lane is never
// more than one step away from either exit, even for a centre-lane fork.
export function forkMod(stage:number,wave:number): Mod | undefined {
  if (stage<1 || ![2,4,6].includes(wave) || (wave===6 && stage<6)) return
  if (stage<4) return 'blast'
  if (stage<8) return mods[(stage+wave/2)%2]
  // Rotate the order and leave some roads with a repeatable specialization.
  const patterns = ['012','120','201','002','110','221']
  const key=contracts[Math.floor(stage/6)][stage%6]
  let pattern=patterns[(stage+1)%patterns.length]
  if(key==='full')pattern=patterns[Math.floor(stage/6)%3]
  if(key==='stack')pattern=patterns[3+Math.floor(stage/6)%3]
  if(key==='mark')pattern='201'
  if(key==='ice')pattern='110'
  if(key==='blast')pattern='002'
  return mods[Number(pattern[wave/2-1])]
}
export function forkLane(route:number[],wave:number) {
  const gate=route[wave-1]
  return gate===0 ? (route[wave] || route[wave-2] || -1) : 0
}

// Unlocks use unique mission clears. Nothing is consumed by changing a build.
export const parts = [
  {slot:0,id:'split',name:'分裂弹',cost:1,at:0,desc:'副弹打后排，伤害 45%。首领战伤害 −8%。'},
  {slot:0,id:'heavy',name:'穿甲弹',cost:2,at:5,desc:'对重型和首领 +32%，对其他敌人 −12%。'},
  {slot:0,id:'cryo',name:'冷冻弹',cost:2,at:14,desc:'首发冰冻每个目标，命中冰冻目标伤害 +20%。'},
  {slot:0,id:'burst',name:'连发弹',cost:2,at:26,desc:'每第 3 发额外打 1 次，单发伤害 −15%。'},
  {slot:0,id:'arc',name:'电弧弹',cost:3,at:39,desc:'标记引爆时弹射两人。无后排时追加 1 倍伤害。'},
  {slot:1,id:'bumper',name:'防撞梁',cost:1,at:0,desc:'每波首次受撞伤害减半。护盾优先。'},
  {slot:1,id:'coil',name:'蓄能轮',cost:1,at:8,desc:'一串收齐 5 件补给，下一道门初值 +5。'},
  {slot:1,id:'nitro',name:'增压泵',cost:2,at:17,desc:'护盾补给改为下波前 7 秒攻速 +40%。'},
  {slot:1,id:'rebound',name:'反击装甲',cost:2,at:29,desc:'闪避成功后 2 秒暴击。最后半秒闪避再补 1 盾。'},
  {slot:1,id:'reserve',name:'备用电池',cost:3,at:43,desc:'第一次致命伤回 40% 耐久，两层护盾。超时除外。'},
  {slot:2,id:'primer',name:'起爆器',cost:1,at:2,desc:'爆破可命中第 2 名后排。每 10 次溅射修复 8 点。'},
  {slot:2,id:'shatter',name:'碎冰器',cost:2,at:11,desc:'冰冻目标被爆破或标记引爆时，额外受 1 倍伤害。'},
  {slot:2,id:'echo',name:'双重回路',cost:2,at:20,desc:'第一扇成功通过的战术门直接获得 2 层。'},
  {slot:2,id:'tracker',name:'追踪器',cost:2,at:32,desc:'自带 1 层标记，每第 3 击引爆，改走主门也有效。'},
  {slot:2,id:'triad',name:'三相回路',cost:3,at:45,desc:'凑齐三种战术后每发暴击。重复种类每次加 1 盾。'},
] as const
export type Part = typeof parts[number]['id']
export const cleared=(save:Profile)=>save.stars.filter(Boolean).length
export const medals=(save:Profile)=>save.bounties.filter(Boolean).length
export const powerSteps=[4,10,18,27,36]
export const capacity=(save:Profile)=>2+powerSteps.filter(n=>cleared(save)>=n).length+Number(medals(save)>=6)
const demand=(ids:string[])=>parts.reduce((sum,p)=>sum+(ids[p.slot]===p.id?p.cost:0),0)
export const used=(save:Profile)=>demand(save.loadout)
export function fit(save:Profile,index:number) {
  const part=parts[index]
  if(!part || cleared(save)<part.at)return false
  const next=save.loadout.slice()
  next[part.slot]=next[part.slot]===part.id ? '' : part.id
  if(demand(next)>capacity(save))return false
  save.loadout=next
  return true
}

export const hazards = [
  {name:'红线',desc:'每过一道非正数门或绕门，损失 25 耐久，穿盾。'},
  {name:'狂奔',desc:'快跑者速度提高 35%，受冰冻后失去加速。'},
  {name:'铁壁',desc:'重型耐久翻倍，穿甲弹或标记可抵消。'},
  {name:'断供',desc:'补给没有维修和护盾，首领连续冲锋。'},
  {name:'反扑',desc:'躲开冲锋后 3 秒内可打出全额伤害，其余时间首领减伤 45%。'},
  {name:'干扰',desc:'门初值再减 7，收齐上一串补给即可消除。'},
  {name:'腐蚀',desc:'漏掉的活敌人每只扣 6 耐久，无视车道和护盾。'},
  {name:'封桥',desc:'首领限时 24 秒。躲开冲锋可暂时解除 35% 减伤，持续 3 秒。'},
]
// The road rule applies during the run. The contract goal only conditions the
// medal and payout, never access to the next campaign mission.
const objectives = {
  blue:'六门全蓝', blast:'触发 8 次爆破溅射', pair:'穿过两扇战术门', loot:'收齐 30 件补给',
  ice:'冰冻 15 名敌人', clock:'20 秒内击败首领', mark:'引爆 10 次标记', safe:'首领冲锋零命中',
  gear:'以至少 80% 耐久通关', combo:'获得两种战术效果', clean:'全程不损失耐久',
  stack:'同一战术达到两层', full:'集齐三种战术效果', speed:'16 秒内击败首领',
  venture:'穿过三扇战术门',
}
const contracts:(keyof typeof objectives)[][]=[
  ['blue','blast','pair','loot','ice','clock'],
  ['ice','safe','combo','blast','stack','clock'],
  ['mark','loot','gear','stack','combo','safe'],
  ['full','pair','clock','ice','gear','venture'],
  ['blast','safe','stack','gear','full','clock'],
  ['loot','combo','mark','blue','safe','venture'],
  ['full','ice','clean','stack','blast','clock'],
  ['mark','combo','speed','stack','gear','full'],
]
export function hazard(stage:number) {
  const chapter=Math.floor(stage/6)
  const key=contracts[chapter][stage%6]
  const rule=hazards[chapter]
  const goal=objectives[key]
  return {key,name:rule.name,goal,rule:rule.desc,desc:rule.desc+' 达标条件为'+goal+'。'}
}
export const bounty=(stage:number)=>120+30*Math.floor(stage/6)
// Suggested presets are for the trial guide and reproducible balance tests.
export function loadPreset(save:Profile) {
  const draft={...save,loadout:['','','']}
  const chapter=Math.floor(save.stage/6)
  const preferred=save.stage===47 ? ['split','coil','triad'] : save.stage===38 ? ['cryo','coil','tracker'] : [
    ['bumper','split','primer'],['coil','split','primer'],['heavy','coil','shatter'],
    ['cryo','coil','shatter'],['heavy','rebound','echo'],['burst','coil','tracker'],
    ['arc','tracker','coil'],['arc','rebound','tracker']
  ][chapter]
  for(const id of [...preferred,'heavy','coil','primer','split','bumper']){
    const index=parts.findIndex(p=>p.id===id)
    if(!draft.loadout[parts[index].slot])fit(draft,index)
  }
  return draft.loadout
}
