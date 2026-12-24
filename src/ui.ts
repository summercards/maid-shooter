import { asset } from './resource'
import { heroes, stages, trainPrice, maxRank, spacing, contact, cruiseSeconds, gateSeconds, supplySeconds,
  garage, starCount, rescueStages, type Profile, type Run } from './game.ts'
import { capacity, used, hazard, modNames, modEffect, parts, forkMod, forkLane, type Mod } from './tactics.ts'
import { chapterSize } from './campaign.ts'
import { coin, icon, logo, stars } from './art'
import type { World } from './world'

export const two = (n:number) => String(n).padStart(2,'0')
const money = (gold:number) => `<div class="money">${coin}<b>${gold.toLocaleString('en-US')}</b></div>`
const control = (act:string, label:string, glyph=act) => `<button data-act="${act}" class="control" title="${label}" aria-label="${label}">${icon(glyph)}</button>`
const side=(lane:number)=>['左','中','右'][lane+1]
const volume = (save:Profile) => control('audio',save.sound?'关闭声音':'开启声音',save.sound?'sound':'mute')
const close = control('close','返回')
const face = (id:string) => `<span class="face"><img alt="" src="${asset('/riders/'+id+'-face.webp')}"></span>`
const heading = (title:string,en:string) => `<header><span class="kicker">${en}</span><h1>${title}</h1></header>`
const goal = (i:number) => `通关 · 击败 ${stages[i].goal} 个敌人 · 剩余耐久至少 50%`
const hint = '左右滑动或点按两侧换道，自动攻击同道敌人'
export const loading = `<div class="loading">${logo}<span>正在驶入僵尸镇…</span></div>`
export function home(save:Profile) {
  const rider=heroes[save.active]
  return `<section class="home">
    ${logo}
    <div class="toolbar">
      <button class="dark build-button" data-act="workshop">${icon('bolt')} 改装台 <b>${used(save)}/${capacity(save)}</b></button>
      ${money(save.gold)}${volume(save)}${control('help','玩法说明')}${document.fullscreenEnabled?control('fullscreen','切换全屏','expand'):''}</div>
    <button class="switch dark" data-act="crew" aria-label="队员整备，当前出战${rider.name}" style="--hero:${rider.color}">
      ${face(rider.id)}
      <span class="call"><small>${rider.id.toUpperCase()} <em>LV.${two(save.ranks[save.active])}</em></small><strong>${rider.name}</strong></span>
      <span class="switch-icon">${icon('swap')}<small>队员</small></span>
    </button>
    <div class="launch">
      ${save.hard?'<button class="danger-mode" data-act="workshop">'+icon('skull')+hazard(save.stage).name+' · '+hazard(save.stage).goal+'</button>':''}
      <button class="route dark" data-act="routes" aria-label="选择关卡，当前第${save.stage+1}关${stages[save.stage].name}">${icon('flag')}<b>${two(save.stage+1)}</b> <strong>${stages[save.stage].name}</strong>${stars(save.stars[save.stage])}${icon('right')}</button>
      <button class="go primary" data-act="start"><span>开始战斗</span>${icon('boost')}</button>
    </div>
  </section>`
}

function milestone(total:number, gained=0) {
  const unlocked=garage.find(g=>g.stars<=total && g.stars>total-gained)
  const next=garage.find(g=>g.stars>total)
  const text=unlocked?'全队已强化 · '+unlocked.label:next?'下次强化 · '+next.label:'全队强化已全部解锁'
  const count=unlocked?total:total+' / '+(next?.stars??stages.length*3)
  return `<span class="milestone${unlocked?' achieved':''}">${icon('star')}
    <b>${count}</b><span>${text}</span></span>`
}
export function routes(save:Profile, page=stages[save.stage].chapter) {
  const chapterCount=Math.ceil(stages.length/chapterSize)
  const first=page*chapterSize
  const group=stages.slice(first,first+chapterSize)
  const total=starCount(save)
  return `<section class="modal" aria-label="选择关卡"><div class="panel paths">
    <div class="path-head">
      ${heading(group[0].title,'CHAPTER '+two(page+1)+' / '+two(chapterCount))}
      <button class="alt" aria-label="上一章" data-act="page-${page-1}" ${page===0?'disabled':''}>${icon('left')}</button>
      <button class="alt" aria-label="下一章" data-act="page-${page+1}" ${page===chapterCount-1?'disabled':''}>${icon('right')}</button>
      ${close}
    </div>
    <details class="perks">
      <summary aria-label="查看全队强化">
        ${milestone(total)}
        <span class="milestone">${icon('star')}<b>${total} / ${stages.length*3}</b><span>全队强化 · 点击收起</span></span>
        ${icon('right')}
      </summary>
      <div class="perk-list">${garage.map(perk=>`
        <div class="${total>=perk.stars?'earned':''}">
          ${icon(total>=perk.stars?'star':'lock')}<b>${perk.stars}</b>${perk.label}
        </div>`).join('')}</div>
    </details>
    <div class="path-list">${group.map((stage,j)=>{
      const i=first+j, locked=i>0&&!save.stars[i-1]
      const score=locked?'通关上一关解锁':save.hard?(save.bounties[i]?'已获勋章':'高危 · 未完成'):'击败 '+save.best[i]+' / '+stage.goal
      return `<button class="path ${save.stage===i?'selected':''}" data-act="stage-${i}" ${locked?'disabled':''}>
        <b>${two(i+1)}</b><span><strong>${stage.name}</strong>
          <small>建议 LV.${two(stage.recommend)}　${score}</small></span>
        ${locked?icon('lock'):stars(save.stars[i])}</button>`
    }).join('')}</div>
    <footer>通关、达成击败目标、保留一半耐久各得一星</footer>
  </div></section>`
}

export function crew(save:Profile, index:number) {
  const h=heroes[index], rank=save.ranks[index]
  const active=save.active===index
  const plus=Math.max(0,rank-1)
  const arrival=rescueStages[index]
  const found=!!save.stars[arrival-2]
  const lockedHint=found?'第 '+arrival+' 关起，留意第 3、5 扇门上的头像。打成正数，同道穿门救出她。':'第 '+arrival+' 关起可以遇见'+h.name+'。'
  const joinRank=Math.max(1,Math.max(...save.ranks)-2)
  return `<section class="modal"><div class="panel roster" style="--hero:${h.color}">
    ${close}${heading('队员整备','SQUAD')}${money(save.gold)}
    <div class="details">
      <div class="full"><div>${h.id.toUpperCase()}</div><img src="${asset('/riders/'+h.id+'-full.webp')}" alt="${h.name}"></div>
      <div class="bio">
        <h2>${h.name} <em>${rank?'LV.'+two(rank):'未解锁'}</em></h2>
        <p class="stats">耐久 <b>${h.hp+plus*8}</b> 攻击 <b>${(h.power*(1+plus*.08)).toFixed(1)}</b> 攻速 <b>${h.rate}/s</b></p>
        <h3>${icon('bolt')}${h.trait}</h3><p>${h.detail}</p>
        <div class="training">${rank ? rank===maxRank?'已达到最高等级':'训练后　耐久 +8　基础攻击 +8%':lockedHint}</div>
        <div class="train">
          ${!rank?`<div class="pending">${icon('lock')} 预计加入等级　LV.${two(joinRank)}</div>`:''}
          ${rank&&!active?'<button data-act="deploy" class="alt">出战</button>':''}
          ${rank&&rank<maxRank?`<button class="primary" data-act="invest">训练 ${coin}${trainPrice(rank)}</button>`:active?'<button class="alt" disabled>出战中</button>':''}
        </div>
      </div>
    </div>
    <div class="team">${[1,0,2].map(i=>`<button class="dark ${i===index?'selected':''}" style="--hero:${heroes[i].color}" data-act="hero-${i}">
      ${face(heroes[i].id)}<span>${heroes[i].name}<small>${!save.ranks[i]?icon('lock')+' 未解锁':save.active===i?'出战中':'LV.'+two(save.ranks[i])}</small></span>
    </button>`).join('')}</div>
  </div></section>`
}
export function help() {
  return `<section class="modal"><div class="panel guide">${close}${heading('玩法说明','HOW TO PLAY')}
    <article>${icon('swap')}<div><h3>左右换道</h3>按 A / D 或方向键，也可左右滑动、点按屏幕两侧。每次移动一条车道。</div></article>
    <article>${icon('target')}<div><h3>追击与闪避</h3>留在同道自动攻击，跟着补给换道。首领蓄力时按箭头躲开。</div></article>
    <article>${icon('speed')}<div><h3>数字门</h3>同道连射把数字打成正数，穿过蓝门叠加本局火力或攻速。穿过红门最多损失 12 点耐久。</div></article>
    <article>${icon('pierce')}<div><h3>双门分流</h3>第 2 关起可选邻道战术门，少拿 9 点增幅换爆破、冰冻或标记。同类叠至 3 层，穿门后留在原道打怪。</div></article>
    <article>${icon('bolt')}<div><h3>强化队伍</h3>收集金币，在队员整备中换人或训练，最高 ${maxRank} 级。通关集星，永久强化全队。</div></article>
    <button class="primary" data-act="close">知道了</button>
  </div></section>`
}
export function pause(save:Profile,r:Run) {
  return `<section class="modal"><div class="panel pause">
    ${volume(save)}${heading('战斗暂停','PAUSED')}
    <p>${two(r.stage+1)}　${r.course.name}　·　击败 ${r.kills}</p>
    <p>${r.hard?hazard(r.stage).desc:hint}</p>
    <p class="build-readout">${parts.filter(p=>r.has(p.id)).map(p=>p.name).join('　') || '标准配置'}<br>
      爆破 · 击杀溅射　冰冻 · 减速延长预警<br>标记 · 连射同一目标引爆　同类最多 3 层</p>
    <button class="primary" data-act="resume">继续战斗</button>
    <div class="actions"><button class="alt" data-act="restart">重新开始</button><button class="alt" data-act="home">返回主页</button></div>
    <footer>重新开始或返回主页将放弃本局奖励</footer>
  </div></section>`
}
export function result(r:Run, gold:number, save:Profile) {
  const win=r.status==='won', next=win&&r.stage<stages.length-1
  const recommend=stages[r.stage+Number(next)].recommend
  const report=r.extraGold?'委托达标 · 额外 +'+r.extraGold+' 金币':r.hard&&win?(r.contractMet?'委托达标 · 已领取':'未达标 · '+hazard(r.stage).goal):''
  const newPart=r.unlocked.length?'新部件 · '+r.unlocked.join('、'):''
  return `<section class="modal"><div class="panel result">
    ${heading(win?next?'突围成功':'全线通关':'突围失败', two(r.stage+1)+'　/　'+r.course.name)}
    ${win?stars(r.stars):''}
    <p>${win?("星级目标　"+goal(r.stage)):r.bossTimer>=r.limit?'首领战超时，跟随首领换道以持续攻击':'车辆耐久耗尽，注意躲开预警车道和近处的敌人'}</p>
    <div class="results"><div>击败<b>${r.kills}</b></div><div>行程<b>${Math.floor(r.distance)}m</b></div><div>获得金币<b>${coin} +${gold}</b></div></div>
    ${win?milestone(starCount(save),r.gainedStars):''}
    ${report||newPart?'<div class="new-tech">'+[newPart,report].filter(Boolean).join('　')+'</div>':''}
    <button class="primary" data-act="${next?'next':'restart'}">${next?'下一关':'再来一局'}${r.rank<recommend?' · 建议 LV.'+two(recommend):''}${icon('boost')}</button>
    <div class="actions"><button class="alt" data-act="workshop">改装台</button><button class="alt" data-act="crew">${r.joined.length?'查看新队员':'队员整备'}</button><button class="alt" data-act="home">返回主页</button></div>
  </div></section>`
}

export function hud(r:Run) {
  return `<section class="hud">
    <div class="driver dark" style="--hero:${r.hero.color}">
      ${face(r.hero.id)}
      <div class="gauges"><div class="vitals"><b>${r.hero.id.toUpperCase()}</b><span id="hp"></span><b id="level"></b></div>
        <div class="meter health"><i id="health"></i></div>
      </div>
    </div>
    <div id="boosts"></div><div id="tactics"></div>
    <div class="wave dark">
      <b id="wave"></b><div class="meter"><i id="progress"></i></div><b id="timer"></b>
    </div>
    <div class="toolbar"><div class="sector dark"><b>${r.hard?'高危 · '+hazard(r.stage).name:r.course.title}</b><em id="objective">SECTOR ${two(r.stage+1)}</em></div>${control('pause','暂停战斗')}</div>
    <div class="tally dark">${icon('skull')} <b id="kills"></b><span class="wallet">${coin}<span id="credit" hidden>${coin}<strong>+5</strong></span></span><b id="gold"></b></div>
    <div id="radar" aria-label="前方三条车道"></div>
    <div id="danger"></div>
    <button class="steer lhs" data-act="left" aria-label="向左换道">${icon('left')}<small>A</small></button>
    <button class="steer rhs" data-act="right" aria-label="向右换道">${icon('right')}<small>D</small></button>
    <div id="hint"></div>
    <div id="markers"></div>
    <div id="injury"></div>
    <div id="surge" role="status"></div>
  </section>`
}
export function showBoost(kind:'power'|'rate',value:number,id:number,rank?:number,mod?:Mod){
  const node=document.getElementById('surge')!
  const bonus=`${icon(kind==='power'?'bolt':'speed')}${kind==='power'?'火力':'攻速'} <b>+${value}%</b>`
  const h=heroes[id]
  const reply=id===1?'我上车啦！下把换我扫！':'久等了。下一程交给我吧。'
  node.innerHTML=h
    ? `<span class="welcome" style="--hero:${h.color}"><img alt="" src="${asset('/riders/'+h.id+'-face.webp')}">
        <strong>${h.name} 加入 <em>LV.${two(rank!)}</em><small>${reply}</small></strong>${bonus}</span>`
    : `<span>${mod?modNames[mod]+'　':''}${bonus}</span>`
  node.onanimationend=()=>node.replaceChildren()
}
export function updateHud(r:Run,w:World) {
  const el=(id:string)=>document.getElementById(id)!
  function set(id:string,value:string) {
    const node=el(id)
    if (node.textContent!==value) node.textContent=value
  }
  const bar=(id:string,n:number)=>{el(id).style.transform='scaleX('+Math.min(1,n)+')'}
  set('level','LV.'+two(r.rank))
  set('hp',(r.shield?'◆'+r.shield+' ':'')+r.hp+'/'+r.maxHp)
  el('hp').classList.toggle('armored',r.shield>0)
  bar('health',r.hp/r.maxHp)
  el('health').classList.toggle('low',r.hp<r.maxHp*.32)
  const phase=r.phase, gate=r.fork && r.destination===r.fork.lane ? r.fork : r.gate
  const hud=el('wave').closest('.hud')!
  hud.classList.toggle('at-gate',!!gate)
  hud.classList.toggle('center-gate',!!gate && (r.fork?r.lane===0:gate.lane===0))
  hud.classList.toggle('positive',!!gate&&gate.value>0)
  const buffs=[r.gatePower?'火力 +'+r.gatePower+'%':'',r.gateRate?'攻速 +'+r.gateRate+'%':'']
  set('boosts',buffs.filter(Boolean).join('　'))
  const abilities=(Object.keys(modNames) as Mod[]).filter(k=>r.mods[k]).map(k=>modNames[k]+r.mods[k])
  if(r.nitro)abilities.push('增压')
  if(r.triad)abilities.push('三相')
  set('tactics',abilities.join(' '))
  if(r.hard){
    const goal=r.objective
    set('objective',goal.text)
    el('objective').classList.toggle('on-target',goal.met)
  }
  const effect=(mod:Mod)=>mod==='mark' && r.has('tracker') ? '每三击引爆' : modEffect[mod]
  set('wave',gate?(gate.kind==='power'?'火力门':'攻速门'):r.boss?r.course.boss:phase==='cruise'?'巡航':phase==='supply'?'连续补给':'WAVE '+r.wave+'/'+r.course.waves)
  set('timer',r.boss?Math.max(0,Math.ceil(r.limit-r.bossTimer))+'s':String(Math.floor(r.distance)).padStart(4,'0')+' M')
  const combatSeconds=r.course.duration-supplySeconds
  bar('progress',gate?1+(gate.z+contact)/(r.course.speed*gateSeconds):r.boss?r.boss.hp/r.boss.max:phase==='cruise'?r.time/cruiseSeconds:
    phase==='supply'?(r.waveTime-combatSeconds)/supplySeconds:r.waveTime/combatSeconds)
  el('progress').classList.toggle('supplies',phase==='supply')
  el('progress').classList.toggle('low',!!r.boss)
  set('kills',String(r.kills))
  set('gold',String(r.gold))
  const credit=el('credit')
  const t=(r.time-r.lastCoin)/.62
  if(t<1){
    credit.hidden=false
    const u=Math.min(1,t/.76)
    const arc=Math.sin(Math.PI*u)
    credit.style.transform='translate('+(-2.8*(1-u))+'em,'+(-2.2*(1-u)-1.7*arc)+'em) scale('+(1+.36*arc)+')'
    credit.style.opacity=String(Math.min(1,(1-t)*5))
    const pulse=Math.sin(Math.PI*Math.max(0,(t-.68)/.32))
    el('gold').style.scale=String(1+.42*pulse)
    el('gold').style.color='#ffe137'
  }else if(!credit.hidden){
    credit.hidden=true
    el('gold').style.scale=''
    el('gold').style.color=''
  }
  const danger=r.warning
  const direction=r.targetLane-r.destination
  const pointTo=(action:string)=>direction<0?'← 向左'+action:'向右'+action+' →'
  let guide=''
  if(phase==='cruise'){
    if(r.hard && r.time<4.4)guide='高危目标 · '+hazard(r.stage).goal
    else if(!r.stage&&r.time<2.4)guide=matchMedia('(pointer:coarse)').matches?hint:'A / D　或　← →　换道　·　同道自动攻击'
    else if(r.waveTime>-1.5)guide=direction?pointTo('打门'):'前方数字门 · 同道自动连射'
    else guide=r.course.focus
  }else if(gate && r.fork && r.gate){
    const mod=r.fork.mod!
    const main=side(r.gate.lane)+'道 · 高增幅'
    const special=side(r.fork.lane)+'道 · '+modNames[mod]
    const lanes=r.gate.lane<r.fork.lane ? [main,special] : [special,main]
    guide=gate.mod ? modNames[mod]+' · '+effect(mod)+(gate.value>0?' · 保持同道':' · 打成正数') : lanes.join('　/　')
  }else if(gate){
    const target=heroes[r.rescueTarget]
    guide=direction?pointTo('打门'):gate.value>0?(target?'穿门救出'+target.name+' · 获得强化':'持续连射 · 穿门强化'):(target?'打成正数 · 营救'+target.name:'打成正数 · 红门变蓝')
    if(!direction && !target && r.comboProgress===2)guide=gate.value>0?'三连门 +6% · 保持同道':'打成正数 · 三连门再加 6%'
  }else if(direction && (!r.boss || r.boss.hp)){
    guide=pointTo(phase==='supply'?'收集':r.boss?'追击':'迎敌')
  }else if(phase==='supply' && forkMod(r.stage,r.wave+1)){
    const mod=forkMod(r.stage,r.wave+1)!
    guide='下一扇可选 · '+side(forkLane(r.course.route,r.wave+1))+'道'+modNames[mod]+' · '+effect(mod)
  }else if(r.boss?.hp && r.counter){
    guide='反击装甲 · 连续暴击'
  }else if(r.boss?.hp && r.exposed && (r.risk===4 || r.risk===7)){
    guide='防护解除 · 集中攻击'
  }else if(r.boss?.hp && r.vulnerable){
    guide='破甲 · 火力翻倍'
  }
  el('hint').classList.toggle('chase-help',!!r.boss)
  set('hint',guide)
  set('danger',danger&&danger.lane===r.destination?pointTo('闪避'):'')
  el('injury').style.opacity=String(Math.max(0,r.grace*1.9-.57))
  const radar=el('radar')
  radar.hidden=phase==='cruise'
  let count=0
  function point(kind:string,x:number,z:number) {
    const dot=radar.children[count++] as HTMLElement ?? radar.appendChild(document.createElement('i'))
    if(dot.classList.contains('gate') && !kind.startsWith('gate')){
      dot.style.background=''
      delete dot.dataset.mod
      delete dot.dataset.value
    }
    dot.className=kind
    dot.style.left=(50+x*12)+'%'
    dot.style.bottom=(11-z*2.4)+'%'
    return dot
  }
  point('player',r.x,0)
  for(const door of [r.gate,r.fork])if(door){
    const dot=point(door.mod?'gate fork':'gate',door.lane*spacing,door.z)
    dot.dataset.value=String(door.value)
    dot.dataset.mod=door.mod??''
    dot.style.background=door.value>0?'#60ffff':'#ff5872'
  }
  for(const enemy of r.enemies) {
    if(enemy.hp>0 && enemy.z>-36)point(enemy.boss?'chief':'enemy',enemy.x,enemy.z)
  }
  for(const g of r.gifts)point('supply',g.lane*spacing,g.z)
  while(radar.children.length>count) radar.lastChild!.remove()
  const markers=el('markers')
  const keep = new Set<string>()
  function follow(id:string,cls:string,pos:number[],html:string){
    keep.add(id)
    let mark=document.getElementById(id)
    if(!mark) {
      mark=document.createElement('span')
      mark.id=id
      mark.className=cls
      mark.innerHTML=html
      markers.append(mark)
    }
    mark.style.left=pos[0]+'%'
    mark.style.top=pos[1]+'%'
    return mark
  }
  if(danger) {
    const warning=follow('warn','warn',w.project(danger.lane*spacing,1,-8),'!')
    warning.hidden=danger.lane===0 && r.lane===0
  }
  for(const e of r.enemies) {
    if(e.hp<=0 || e.boss || e.z< -26 || (e.kind!==2 && e.hp===e.max)) continue
    const mark=follow('mob'+e.id,'mob',w.project(e.x,e.height+.18,e.z),'<i></i>')
    mark.firstElementChild!.setAttribute('style','transform:scaleX('+e.hp/e.max+')')
  }
  for(const child of Array.from(markers.children)) if(!keep.has(child.id)) child.remove()
}
