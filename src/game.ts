import { bounty, fit, forkLane, forkMod, parts, hazard, type Mod, type Part } from './tactics.ts'
import { stages, supplySeconds } from './campaign.ts'
export { stages, supplySeconds }
import { Rail } from './rail.ts'
// Simulation units are metres and seconds. The camera faces down the negative Z axis.
export const lanes = [-1, 0, 1] as const
export const spacing = 2.5
export const contact = 3
export const cruiseSeconds = 6
export const gateSeconds = 4.2
export const trailLength = 5
const firingRange = 26
const visibilityLead = 4
const sceneryLead = 4.6
const fadeIn = (seconds:number) => {
  const t=clamp(seconds/.96,0,1)
  return t*t*(3-2*t)
}
export const heroes = [
  { id: 'rose', name: '萝丝', color: '#ff4678', hp: 100, power: 12, rate: 6, gateStep: 2,
    trait: '精准连击', detail: '每 5 发必定暴击。6 级起每 4 发暴击。' },
  { id: 'amber', name: '琥珀', color: '#ff982d', hp: 130, power: 9, rate: 9, gateStep: 1,
    trait: '应急加速', detail: '半血以下攻速 +40%。6 级起打门每 3 发额外 +1。' },
  { id: 'rosalia', name: '罗莎莉娅', color: '#cd73ff', hp: 110, power: 22, rate: 4, gateStep: 3,
    trait: '蔷薇共鸣', detail: '穿透 1 人，每击败 6 人回复 5 耐久。6 级起只需 5 人。' },
]
export const rescueStages = [31, 31, 37]
export const maxRank = 20
export const trainPrice = (rank: number) => 70 + 110 * (rank-1)
export const garage = [
  { stars:6, label:'开局护盾 +1' },
  { stars:15, label:'维修量 +8' },
  { stars:30, label:'门初值 +3' },
  { stars:48, label:'撞击伤害 −4' },
  { stars:66, label:'每连过三门 +6%' },
  { stars:84, label:'门初值再 +3' },
  { stars:108, label:'对首领伤害 +12%' },
  { stars:126, label:'开局护盾再 +1' },
]
export const starCount = (save:Profile) => save.stars.reduce((sum,n)=>sum+n,0)
export type Profile = {
  convoy?: boolean; gold: number; ranks: number[]; active: number; stage: number; stars: number[]
  best: number[]; sound: boolean; loadout: string[]; bounties: boolean[]; hard: boolean; quick: boolean
}
export function readSave(raw: string | null): Profile {
  let data: Partial<Profile> = {}
  try { data = JSON.parse(raw || '{}') || {} } catch { /* malformed data */ }
  function integer(v: unknown, max: number) {
    return typeof v === 'number' && Number.isSafeInteger(v) && v >= 0 && v <= max ? v : 0
  }
  const ranks = heroes.map((_, i) => integer(data.ranks?.[i], maxRank))
  // Keep the original roster indices for saved games.
  if (data.convoy) ranks[0] ||= 1
  if (!ranks[0] && !ranks[1]) ranks[1] = 1
  const stars = stages.map((_, i) => integer(data.stars?.[i], 3))
  for (let i=1; i<stars.length; i++) if (!stars[i-1]) stars[i] = 0
  const selected = data.convoy ? 0 : integer(data.active,heroes.length-1)
  const stage = integer(data.stage, stages.length - 1)
  const profile:Profile = {
    loadout:['','',''], hard:data.hard===true, quick:data.quick===true,
    bounties:stars.map((n,i)=>!!n && data.bounties?.[i]===true),
    ranks, stars, active: ranks[selected] ? selected : ranks[1] ? 1 : 0, gold: integer(data.gold, 1e9),
    best: stages.map((_, i) => integer(data.best?.[i], 10000)),
    stage: stage && !stars[stage-1] ? 0 : stage, sound: data.sound !== false,
  }
  for(let slot=0;slot<3;slot++){
    const index=parts.findIndex(p=>p.slot===slot && p.id===data.loadout?.[slot])
    if(index>=0)fit(profile,index)
  }
  return profile
}
export function invest(save: Profile, i: number) {
  const rank = save.ranks[i]
  if (!rank || rank >= maxRank) return false
  const cost = trainPrice(rank)
  if (save.gold < cost) return false
  save.gold -= cost
  save.ranks[i]++
  save.active = i
  return true
}
export type Enemy = {
  id: number; kind: number; lane: number; x: number; z: number
  height: number; boss: boolean; hp: number; max: number; hit: number; pace: number
  offset: number; speed: number; arrival?: number; death?: number; lunge?: number; frozenUntil?: number; marks?: number
}
export type Pickup = { id: number; lane: number; z: number; kind: 'coin' | 'heal' | 'shield' }
export type Gate = { lane:number; z:number; value:number; kind:'power' | 'rate'; flash:number; mod?:Mod; shots?:number }
export type Effect =
  | { type:'hit'; id: number; x:number; y:number; z:number; value:number; crit:boolean; kill:boolean; first:boolean; mod?:Mod }
  | { type:'gateHit'; x:number; y:number; z:number; value:number; flipped:boolean }
  | { type:'gatePass'; kind:Gate['kind']; value:number; collected:boolean; lane?:number; mod?:Mod }
  | { type:'gift'; kind:Pickup['kind']; text:string; note:number }
  | { type:'hurt' | 'alert' | 'wave' | 'break'; text:string }

export const clamp = (n:number, lo:number, hi:number) => Math.max(lo, Math.min(n, hi))
const laneAt = (x:number) => Math.round(x / spacing) || 0
const pick = <T>(values: readonly T[], rng: () => number) => values[Math.floor(rng() * values.length)]
export class Run {
  stage: number
  course: typeof stages[number]
  hero: typeof heroes[number]
  status: 'running' | 'won' | 'lost' = 'running'
  time = 0
  distance = 0
  wave = 1
  waveTime = -cruiseSeconds
  private group = 0
  private supply = false
  private nextAlert = 5.6
  private secondCharge = false
  private weakUntil = 0
  private garageLevel:number
  private doorCombo = 0
  joined:number[] = []
  private selectedLane?:number
  private trailItems=0
  private nitroReady=false
  private nitroUntil=0
  private counterUntil=0
  private exposedUntil=0
  private crossedAt=0
  private bumperUsed=false
  private bullets=0
  splashCount=0
  freezeCount=0
  markCount=0
  blueCount=0
  items=0
  scratches=0
  bossCrashes=0
  private revived=false
  private equipment:Set<string>
  readonly hard:boolean
  readonly risk:number
  readonly limit:number
  readonly mods:Record<Mod,number>={blast:0,frost:0,mark:0}
  tacticalGates=0
  extraGold=0
  unlocked:string[]=[]
  fork?:Gate
  gainedStars = 0
  warning: { lane: number; nextLane:number; remaining: number; duration: number } | null = null
  enemies: Enemy[] = []
  gifts: Pickup[] = []
  // Real actors on the far road. Keep them out of aim, collision, and rewards
  // until they cross their original encounter marks.
  incoming:Enemy[]=[]
  private pending:{index:number,actors:Enemy[]}[]=[]
  gate?: Gate
  rescueTarget = -1
  ranks:number[]
  gatePower = 0
  gateRate = 0
  events: Effect[] = []
  boss?: Enemy
  bossTimer = 0
  private bossDestination?: number
  lane = -1
  destination = -1
  x = -spacing
  travel = -1
  settled = 10
  rail = new Rail()
  hp: number
  maxHp: number
  power: number
  rate: number
  shield = 0
  grace = 0
  kills = 0
  rank: number
  lastCoin = -Infinity
  gold = 0
  payout?: number
  shots = 0
  sinceShot = 10
  serial = 0
  random: () => number

  constructor(stage:number, hero:number, rank:number, random = Math.random, ranks?:number[], stars=0, build?:Pick<Profile,'loadout'|'hard'>) {
    this.equipment=new Set(build?.loadout)
    this.hard=build?.hard===true
    this.risk=this.hard ? stages[stage].chapter : -1
    this.limit=this.risk===7 ? 24 : 32
    if(this.has('tracker'))this.mods.mark=1
    this.garageLevel = garage.filter(item=>stars>=item.stars).length
    this.shield = Number(this.garageLevel>=1)+Number(this.garageLevel>=8)
    this.ranks=ranks?.slice()??heroes.map((_,i)=>i===hero?rank:0)
    this.rank = rank
    this.stage = stage
    this.course = stages[stage]
    if (this.course.style==='sprint') this.nextAlert = 3.6
    this.hero = heroes[hero]
    this.maxHp = this.hp = this.hero.hp + (rank - 1) * 8
    this.power = this.hero.power * (1 + (rank - 1) * 0.08)
    this.rate = this.hero.rate
    this.random = random
  }
  has(id:Part) { return this.equipment.has(id) }
  get nitro() { return this.time<this.nitroUntil }
  get counter() { return this.time<this.counterUntil }
  get exposed() { return this.time<this.exposedUntil }
  get triad() { return this.has('triad') && Object.values(this.mods).every(Boolean) }
  get objective() {
    const count=(name:string,n:number,goal:number)=>({met:n>=goal,text:name+' '+Math.min(n,goal)+'/'+goal})
    const timed=(seconds:number)=>({
      met:this.bossTimer<=seconds,
      text:!this.boss ? '首领 ≤'+seconds+'s' : this.bossTimer>seconds ? '委托超时' : '限时 '+Math.ceil(seconds-this.bossTimer)+'s',
    })
    switch(hazard(this.stage).key){
      case 'blue': return count('蓝门',this.blueCount,6)
      case 'blast': return count('溅射',this.splashCount,8)
      case 'pair': return count('战术门',this.tacticalGates,2)
      case 'loot': return count('补给',this.items,30)
      case 'ice': return count('冰冻',this.freezeCount,15)
      case 'clock': return timed(20)
      case 'mark': return count('引爆',this.markCount,10)
      case 'safe': return {met:!this.bossCrashes,text:this.bossCrashes?'已被冲撞':'避开冲锋'}
      case 'gear': return {met:this.hp>=this.maxHp*.8,text:'耐久 '+Math.floor(100*this.hp/this.maxHp)+'% / 80%'}
      case 'combo': return count('种类',Object.values(this.mods).filter(Boolean).length,2)
      case 'clean': return {met:!this.scratches,text:this.scratches?'已经受损':'保持无伤'}
      case 'stack': return count('层数',Math.max(...Object.values(this.mods)),2)
      case 'full': return count('种类',Object.values(this.mods).filter(Boolean).length,3)
      case 'speed': return timed(16)
      case 'venture': return count('战术门',this.tacticalGates,3)
    }
  }
  get contractMet():boolean {
    return this.hard && this.status==='won' && this.objective.met
  }
  get phase() {
    if (this.gate) return 'gate'
    return this.boss ? 'boss' : this.waveTime < 0 ? 'cruise' : this.supply ? 'supply' : 'combat'
  }
  get comboProgress() { return this.garageLevel>=5 ? this.doorCombo%3 : null }
  get vulnerable() { return this.bossTimer < this.weakUntil }
  get targetLane() {
    if(this.supply)return this.course.route[this.wave]
    return this.warning?.nextLane ?? this.bossDestination ?? this.selectedLane ?? this.course.route[this.wave-1]
  }
  // On phones use the near edge of the middle lane so its trail is visible
  // from the previous lane. It stays on that line through the entire turn.
  pickupX(lane:number,portrait=false) {
    if(portrait && lane===0)return .84*(this.selectedLane ?? this.course.route[this.wave-1])
    return lane===0 ? .98*(1-Math.abs(this.travel)) : lane*spacing
  }
  get frequency() { return this.rate * (this.nitro ? 1.4 : 1) * (this.hero.id === 'amber' && this.hp < this.maxHp / 2 ? 1.4 : 1) }
  get stars() { return this.status === 'won' ? 1 + Number(this.kills >= this.course.goal) + Number(this.hp >= this.maxHp / 2) : 0 }

  move(direction: number) {
    if (this.status === 'running') this.destination = clamp(this.destination + direction, -1, 1)
  }
  private enemyHealth(kind:number,boss:boolean) {
    const armor = this.risk===2 && kind===2 && !this.has('heavy') && !this.mods.mark
    const extra=this.hard ? 1.12+this.course.chapter*.035 : 1
    return boss ? Math.round(this.course.bossHP*(this.hard ? 1.18 : 1)) : Math.round([44, 62, 126, 31][kind] * extra * (armor ? 2 : 1) *
      this.course.scale * (1 + (this.wave-1) * 0.1))
  }
  private makeEnemy(lane:number,kind:number,distance:number,boss=false):Enemy {
    const max=this.enemyHealth(kind,boss)
    const offset = boss ? 0 : (this.random() - .5) * .68
    const height = boss ? 2.78 : [1.76, 1.82, 2.15, 1.65][kind]
    const pace = [1, .92, .8, 1.34][kind]
    const enemy = {
      id: ++this.serial, lane, x: lane*spacing + offset, z:-distance, offset,
      speed: this.course.speed + this.course.approach + pace * 2, kind, height, pace, boss, hp:max, max, hit:0,
    }
    return enemy
  }
  spawn(lane:number,kind:number,distance:number,boss=false) {
    const actor=this.makeEnemy(lane,kind,distance,boss)
    this.enemies.push(actor)
    return actor
  }
  private gatePlan(wave:number,seconds:number) {
    // Both distant panels and the real checkpoint use the same definition.
    const order=wave===3?[2,0,1]:wave===5?[0,1,2]:[]
    const rescueTarget=order.find(i=>!this.ranks[i] && this.stage+1>=rescueStages[i]) ?? -1
    const complete=this.trailItems===trailLength
    const {kind,value}=this.course.gates[wave-1]
    const headStart=(this.garageLevel>=3?3:0)+(this.garageLevel>=6?3:0)
    const bonus=complete && this.has('coil') ? 5 : this.risk===5 && !complete ? -7 : 0
    const gate:Gate={lane:this.course.route[wave-1],z:-contact-(gateSeconds+seconds)*this.course.speed,
      flash:0,kind,value:value+headStart+bonus}
    const mod=forkMod(this.stage,wave)
    const fork=mod && rescueTarget<0 ? {...gate,lane:forkLane(this.course.route,wave),mod,value:gate.value-9} : undefined
    return {gate,fork,rescueTarget}
  }
  upcomingGates(){
    if(this.gate||this.boss||(!this.supply&&this.waveTime>=0))return
    const wave=this.wave+Number(this.supply)
    const left=this.supply?this.course.duration-this.waveTime:-this.waveTime
    if(wave>this.course.waves||left>sceneryLead)return
    return {...this.gatePlan(wave,Math.max(0,left)),fade:fadeIn(sceneryLead-left)}
  }
  private startGate(){
    this.waveTime=0
    this.selectedLane=undefined
    this.bumperUsed=false
    const plan=this.gatePlan(this.wave,0)
    this.rescueTarget=plan.rescueTarget
    this.gate=plan.gate
    this.fork=plan.fork
    this.trailItems=0
  }
  private giftKind(i:number):Pickup['kind'] {
    return this.risk!==3 && i===2 ? (this.hp<this.maxHp-12?'heal':'shield'):'coin'
  }
  upcomingGifts(){
    if(this.phase!=='combat')return
    const left=this.course.duration-supplySeconds-this.waveTime
    if(left>sceneryLead||left<0)return
    return {lane:this.course.route[this.wave],z:-15-left*this.course.speed,
      middle:this.giftKind(2),fade:fadeIn(sceneryLead-left)}
  }
  private groupInterval() {
    const pace = this.mods.frost || this.has('cryo') ? .8-.06*this.mods.frost : 1
    const clearance = (41-firingRange+(firingRange-contact)/pace)/(this.course.speed+this.course.approach+1.6) + .12
    return (this.course.duration-supplySeconds-clearance)/(this.course.packs[this.wave-1].length-1)
  }
  private approach(dt:number){
    if(this.boss||this.waveTime<0)return
    if(this.supply){
      const left=this.course.duration-this.waveTime
      if(this.wave===this.course.waves && left<=visibilityLead){
        const boss=this.incoming[0]??this.makeEnemy(this.targetLane,2,28+left*11,true)
        boss.z=-28-left*11
        boss.arrival=fadeIn(visibilityLead-left)
        this.incoming[0]=boss
      }
      return
    }
    const t=this.gate?(this.gate.z+contact)/this.course.speed:this.waveTime
    const packs=this.course.packs[this.wave-1], interval=this.groupInterval()
    let next=this.group+this.pending.length
    while(next<packs.length && next*interval-t<=visibilityLead){
      const side=this.random()<.5?-1:1
      const actors=packs[next].map((kind,i)=>{
        const e=this.makeEnemy(this.targetLane,kind,32+i*3)
        e.offset=side*(i%2 ? -.48 : .48)+e.offset*.5
        e.z-=e.speed*Math.max(0,next*interval-t)
        e.x+=e.offset
        this.incoming.push(e)
        return e
      })
      this.pending.push({index:next++,actors})
    }
    // A choice of door can change both the lane and the frost modifier.
    // Steer the same group smoothly to the chosen exit without re-spawning.
    const lane=this.fork&&this.destination===this.fork.lane ? this.fork.lane : this.targetLane
    for(const {index,actors} of this.pending){
      const left=Math.max(0,index*interval-t)
      actors.forEach((e,i)=>{
        e.lane=lane
        e.x+=clamp(lane*spacing+e.offset-e.x,-4.5*dt,4.5*dt)
        const target=-32-i*3-e.speed*left
        e.z+=clamp(target-e.z,0,dt*e.speed*1.16)
        e.arrival=fadeIn(visibilityLead-left)
      })
    }
    if(!this.gate && this.pending.length && t>=this.group*interval){
      const {actors}=this.pending.shift()!
      this.incoming.splice(0,actors.length)
      this.group++
      actors.forEach((e,i)=>{
        e.z=-32-i*3
        e.hp=e.max=this.enemyHealth(e.kind,false)
        this.enemies.push(e)
      })
    }
  }
  private passGate(main:Gate) {
    const {kind,value,lane,mod}=this.fork?.lane===this.lane ? this.fork : main
    const selected=this.lane===lane
    // Resolve by physical position. No transfer of charge from the other gate.
    if(mod)this.selectedLane=lane
    const branch=this.fork ? {lane,mod} : {}
    this.gate = this.fork = undefined
    this.startNitro()
    this.events.push({type:'gatePass', kind, value, collected:selected, ...branch})
    this.doorCombo=selected && value>0 ? this.doorCombo+1 : 0
    if(this.risk===0 && !this.doorCombo)return this.drain(25)
    if(!selected || !value)return
    if(value<0)return this.takeDamage(Math.min(12,-value))
    this.blueCount++
    if(mod){
      if(this.mods[mod] && this.has('triad'))this.shield=Math.min(2,this.shield+1)
      const gain=this.has('echo') && !this.tacticalGates ? 2 : 1
      this.mods[mod]=Math.min(3,this.mods[mod]+gain)
      this.tacticalGates++
    }
    // Gate percentages add together within the run.
    if(this.rescueTarget>=0) {
      this.ranks[this.rescueTarget]=Math.max(1,Math.max(...this.ranks)-2)
      this.joined.push(this.rescueTarget)
    }
    const total = kind === 'power' ? 'gatePower' : 'gateRate'
    this[kind] *= (100 + this[total] + value) / (100 + this[total])
    this[total] += value
  }
  private advanceWave(dt: number) {
    // The encounter clock waits for the gate. The distant road keeps moving.
    if (this.gate) {
      this.gate.flash = Math.max(0,this.gate.flash-dt*10)
      this.gate.z += dt*this.course.speed
      if(this.fork){
        this.fork.z=this.gate.z
        this.fork.flash=Math.max(0,this.fork.flash-dt*10)
      }
      if (this.gate.z < -contact-1e-9) return this.approach(dt)
      this.passGate(this.gate)
      if (!this.hp) return
    } else if (this.waveTime < 0) {
      this.waveTime += dt
      if (this.waveTime >= -1e-9) this.startGate()
      return
    } else {
      this.waveTime += dt
    }
    if (this.boss) {
      this.bossTimer += dt
      if (this.bossTimer >= this.limit) {
        this.hp = 0
        this.status = 'lost'
        return
      }
      if (this.bossTimer >= this.nextAlert) {
        // Dodge into the next firing lane. The boss follows after its charge.
        const lane = this.boss.lane
        const nextLane = lane===0 ? pick([-1,1],this.random) : 0
        const duration = this.course.warningTime+.15*this.mods.frost
        this.warning = { lane, nextLane, remaining:duration, duration }
        this.events.push({type:'alert',text:'避开红色车道'})
        const style = this.course.style
        const enraged = this.boss.hp <= this.boss.max/2
        const double = this.risk===3 || style==='double' || (style==='final' && enraged)
        const quick = style==='sprint' || (style==='rage' && enraged)
        // A pair of charges has a longer breathing space after its second hit.
        this.secondCharge = double && !this.secondCharge
        this.nextAlert += double ? (this.secondCharge ? 3.1 : 7.4) : quick ? 4.4 : 7-.25*this.course.chapter
      }
      return
    }
    if (this.waveTime >= this.course.duration) {
      this.wave++
      this.selectedLane=undefined
      this.waveTime = 0
      this.group = 0
      this.supply = false
      if (this.wave > this.course.waves) {
        this.startNitro()
        this.boss = this.incoming.shift()??this.makeEnemy(this.targetLane,2,28,true)
        this.boss.z=-28
        this.enemies.push(this.boss)
        this.events.push({type:'wave',text:this.course.boss + ' 来袭'})
        return
      }
      this.events.push({type:'wave',text:'第 ' + this.wave + ' 波'})
      this.startGate()
      return
    }
    this.approach(dt)
    if (this.supply) return
    const combatSeconds = this.course.duration - supplySeconds
    if (this.waveTime>=combatSeconds && !this.enemies.length) {
      this.supply=true
      // 1.9 seconds to steer, then a pickup every 0.71 seconds.
      for(let i=0;i<trailLength;i++){
        const kind = this.giftKind(i)
        this.gifts.push({id:++this.serial,lane:this.targetLane,kind,z:-15-i*4.5})
      }
    }
  }
  private startNitro(){
    if(this.nitroReady)this.nitroUntil=this.time+7
    this.nitroReady=false
  }
  private drain(damage:number) {
    this.scratches++
    this.hp=Math.max(0,this.hp-damage)
    this.events.push({type:'hurt',text:'−'+damage})
    if(this.hp)return
    if(!this.revived && this.has('reserve')){
      this.revived=true
      this.hp=Math.ceil(this.maxHp*.4)
      this.shield=2
      this.events.push({type:'break',text:'备用电池 · 应急启动'})
    }else this.status='lost'
  }
  private takeDamage(damage:number,collision=false) {
    if (this.grace > 0) return
    this.grace = .72
    if (this.shield) {
      this.shield--
      this.events.push({type:'break', text:'护盾抵挡'})
      return
    }
    if(collision && this.has('bumper') && !this.bumperUsed){
      damage=Math.ceil(damage*.5)
      this.bumperUsed=true
    }
    this.drain(damage)
  }
  private heal(amount: number) { this.hp = Math.min(this.hp+amount, this.maxHp) }

  private shoot() {
    if (this.sinceShot < 1 / this.frequency) return
    const gate = this.fork?.lane===this.lane ? this.fork : this.gate
    if (gate && (gate.lane !== this.lane || gate.z < -firingRange)) return
    const targets = this.enemies.filter(e => e.lane === this.lane && e.hp > 0 && e.z >= -firingRange)
      .sort((a,b)=>b.z-a.z)
    if (!gate && !targets.length) return
    this.sinceShot = Math.min(.012, this.sinceShot - 1/this.frequency)
    this.shots++
    if (gate) {
      const previous = gate.value
      // Charge the combo on the door itself so the number the driver sees
      // before crossing always matches the actual power or rate reward.
      gate.shots=(gate.shots??0)+1
      gate.value += this.hero.gateStep
      if (this.hero.id==='amber' && this.rank>=6 && gate.shots%3===0) gate.value++
      if (previous<=0 && gate.value>0 && this.comboProgress===2) gate.value+=6
      gate.flash = 1
      this.events.push({type:'gateHit', x:gate.lane*spacing, y:1.7, z:gate.z,
        value:gate.value, flipped:previous <= 0 && gate.value > 0})
      return
    }
    this.bullets++
    this.fireVolley(targets)
    if(this.has('burst') && this.bullets%3===0)this.fireVolley(targets.filter(e=>e.hp>0))
  }

  private fireVolley(targets:Enemy[]) {
    const crit=this.triad || this.counter || (this.hero.id==='rose' && this.shots%(this.rank>=6?4:5)===0)
    const hits=1+Number(this.hero.id==='rosalia')
    const base=this.power*(this.has('burst') ? .85 : 1)
    for(const [i,e] of targets.slice(0,hits).entries()){
      if(!e.hp)continue
      const rear=targets.slice(i+1).filter(t=>t.hp>0)
      const frozen=(e.frozenUntil??0)>this.time
      const icy=this.mods.frost>0 || (this.has('cryo') && e.frozenUntil===undefined)
      if(icy && e.frozenUntil===undefined)this.freezeCount++
      if(icy)e.frozenUntil=this.time+1.25
      e.marks=(e.marks??0)+1
      const marked=this.mods.mark>0 && e.marks%(this.has('tracker') ? 3 : 4)===0
      let multiplier=crit ? 2 : 1
      if(this.has('heavy'))multiplier*=e.kind===2 ? 1.32 : .88
      if(this.has('cryo') && frozen)multiplier*=1.2
      if(e.boss){
        if(this.has('split'))multiplier*=.92
        if(this.vulnerable)multiplier*=2
        if(this.garageLevel>=7)multiplier*=1.12
        if(!this.exposed && (this.risk===4||this.risk===7))multiplier*=this.risk===4 ? .55 : .65
      }
      if(marked){
        this.markCount++
        multiplier+=.6*this.mods.mark
        if(this.has('shatter') && frozen)multiplier++
        if(this.has('arc') && !rear.length)multiplier++
      }
      const element=marked ? 'mark' : icy ? 'frost' : undefined
      this.hit(e,base*multiplier,crit,i===0,element)
      if(marked && this.has('arc')){
        for(const other of rear.slice(0,2))this.hit(other,base,false,false,'mark')
      }
      if(i===0 && this.has('split') && targets[hits])this.hit(targets[hits],base*.45,false,false)
      // Only a direct kill detonates. Secondary kills never recurse.
      if(!e.hp && this.mods.blast){
        for(const other of rear.filter(t=>t.hp>0).slice(0,this.has('primer') ? 2 : 1)){
          const shatter=this.has('shatter') && (other.frozenUntil??0)>this.time
          this.hit(other,base*(.9*this.mods.blast+Number(shatter)),false,false,'blast')
          this.splashCount++
          if(this.has('primer') && this.splashCount%10===0)this.heal(8)
        }
      }
    }
  }
  private hit(e:Enemy,raw:number,crit:boolean,first:boolean,mod?:Mod) {
    if(!e.hp)return
    const value=Math.max(1,Math.round(raw))
    e.hp=Math.max(0,e.hp-value)
    e.hit=1
    this.events.push({type:'hit',id:e.id,x:e.x,y:e.height*.61,z:e.z,value,crit,kill:!e.hp,first,mod})
    if(e.hp)return
    e.death=0
    this.kills++
    this.gold+=e.boss ? 50 : e.kind===2 ? 5 : 2
    if(this.hero.id==='rosalia' && this.kills%(this.rank>=6?5:6)===0)this.heal(5)
    if(e.boss)this.warning=null
  }
  step(dt: number) {
    if (this.status !== 'running' || dt <= 0 || !Number.isFinite(dt)) return
    this.time += dt
    this.distance += dt * this.course.speed
    this.grace = Math.max(0,this.grace-dt)
    this.sinceShot += dt
    // Preserve the eased lateral movement of the authored 24 fps run.
    // A reversal follows the same path back and never teleports the vehicle.
    const delta = this.destination - this.travel
    this.settled = delta ? 0 : this.settled + dt
    const previous = this.travel
    this.travel += clamp(delta,-dt*24/16,dt*24/16)
    this.rail.step(previous,this.travel,dt)
    const t = Math.abs(this.travel)
    this.x = spacing * this.travel * t * (3 - 2*t)
    const oldLane=this.lane
    this.lane = laneAt(this.x)
    if(this.lane!==oldLane)this.crossedAt=this.time

    if (this.boss?.hp === 0) {
      this.boss.death = (this.boss.death || 0) + dt*1.6
      if (this.boss.death >= 1) this.status = 'won'
      return
    }
    this.advanceWave(dt)
    if (this.status!=='running') return
    if (this.warning && (this.warning.remaining -= dt) <= 0) {
      const lane = this.warning.lane
      if(this.lane===lane){
        this.bossCrashes++
        this.takeDamage(38+this.course.chapter*2)
      }
      else {
        this.exposedUntil=this.time+3
        if(this.course.style==='shell' || this.course.style==='final')this.weakUntil=this.bossTimer+2.25
        if(this.has('rebound')){
          this.counterUntil=this.time+2
          if(this.time-this.crossedAt<=.5)this.shield=Math.min(2,this.shield+1)
        }
      }
      this.bossDestination = this.warning.nextLane
      this.warning = null
    }
    if (!this.hp) return
    this.gifts = this.gifts.filter(g => {
      g.z += dt*this.course.speed
      if (g.z < -contact) return true
      if (g.lane === this.lane) {
        this.trailItems++
        this.items++
        const repair = this.garageLevel>=2 ? 32 : 24
        if (g.kind === 'heal') this.heal(repair)
        if(g.kind==='shield'){
          if(this.has('nitro'))this.nitroReady=true
          else this.shield=Math.min(2,this.shield+1)
        }
        if (g.kind === 'coin') { this.gold += 5; this.lastCoin=this.time }
        this.events.push({type:'gift',kind:g.kind,note:trailLength-this.gifts.length,text:{heal:'耐久 +'+repair, shield:this.nitroReady?'增压就绪':'护盾 ×'+this.shield,coin:'金币 +5'}[g.kind]})
      }
      return false
    })
    this.enemies = this.enemies.filter(e => {
      e.hit = Math.max(0,e.hit-dt*8)
      if (e.boss) {
        e.z = Math.min(-9.7, e.z+dt*11)
        const goal = (this.bossDestination ?? e.lane) * spacing
        e.x += clamp(goal-e.x,-dt*7,dt*7)
        e.lane = laneAt(e.x)
        return true
      }
      const ice=(e.frozenUntil??0)>this.time
      const pace=ice ? .8-.06*this.mods.frost : this.risk===1 && e.kind===3 ? 1.35 : 1
      e.z += e.speed*dt*pace
      const goalX=e.lane*spacing+e.offset*clamp((-e.z-contact)/6,0,1)
      e.x+=clamp(goalX-e.x,-4.5*dt,4.5*dt)
      if (e.death !== undefined) {
        e.death += dt*3
        return e.death < 1 && e.z < -contact
      }
      if (e.z > -7) e.lunge = (7+e.z)/4
      if (e.z < -contact) return true
      if(this.risk===6 && this.hp)this.drain(6)
      if(e.lane===this.lane && this.hp)this.takeDamage((e.kind===2 ? 18 : 10)+this.course.impact-(this.garageLevel>=4?4:0),true)
      return false
    })
    if (!this.hp) return
    this.shoot()
  }
}
export function settle(save:Profile, run:Run) {
  if (run.status !== 'won' && run.status !== 'lost') return 0
  if (run.payout !== undefined) return run.payout
  const i = run.stage
  if(run.contractMet && !save.bounties[i]){
    run.extraGold=bounty(i)
    save.bounties[i]=true
  }
  if(run.stars && !save.stars[i]){
    run.unlocked=parts.filter(p=>p.at===i+1).map(p=>p.name)
  }
  const reward = run.gold + run.extraGold + (run.stars ? 40 + 12*run.course.chapter + (save.stars[i] ? 0 : run.course.finale ? 180 : 60) : 0)
  save.ranks=save.ranks.map((rank,i)=>Math.max(rank,run.ranks[i]))
  save.gold += reward
  run.gainedStars = Math.max(0,run.stars-save.stars[i])
  save.stars[i] = Math.max(run.stars,save.stars[i])
  save.best[i] = Math.max(run.kills,save.best[i])
  if (run.stars) save.stage = Math.min(i+1,stages.length-1)
  run.payout = reward
  return reward
}
