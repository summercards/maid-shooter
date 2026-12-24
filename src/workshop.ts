import type { Profile } from './game.ts'
import { coin, icon } from './art'
import { bounty, capacity, cleared, hazard, medals, parts, powerSteps, used } from './tactics.ts'
import './workshop.css'

const sockets = [
  {name:'弹药', icon:'pierce'},
  {name:'底盘', icon:'shield'},
  {name:'联动', icon:'bolt'},
]

export function workshop(save:Profile, slot:number) {
  const count=cleared(save), max=capacity(save), draw=used(save)
  const next=powerSteps.find(n=>count<n)
  const awards=medals(save), paid=save.bounties[save.stage]
  const risk=hazard(save.stage)
  const fitted=save.loadout.map(id=>parts.find(p=>p.id===id))
  const free=max-draw+(fitted[slot]?.cost??0)
  const pips=Array.from({length:max},(_,i)=>`<i class="${i<draw?'filled':''}"></i>`).join('')
  const tabs=sockets.map(({name,icon:glyph},i)=>{
    const part=fitted[i]
    return `<button class="socket" data-act="socket-${i}" aria-pressed="${slot===i}">
      ${icon(glyph)}<span><small>${name}</small><strong>${part?.name??'未安装'}</strong></span>
      ${part?`<b>${icon('bolt')}${part.cost}</b>`:icon('plus')}
    </button>`
  }).join('')
  const choices=parts.map((p,i)=>{
    if(p.slot!==slot)return ''
    const on=p===fitted[slot], locked=p.at>count, short=p.cost-free
    const action=locked ? icon('lock')+' 通关 '+p.at+' 关'
      : on ? '已装 · 拆下' : short>0 ? '电力差 '+short : fitted[slot]?'替换':'安装'
    return `<button class="part${!locked && short>0?' short':''}" data-act="part-${i}"
        aria-pressed="${on}" ${locked?'disabled':''}>
      <span><strong>${p.name} <b>${icon('bolt')}${p.cost}</b></strong><small>${p.desc}</small></span>
      <span class="fit">${action}</span>
    </button>`
  }).join('')
  return `<section class="modal workshop-overlay" aria-label="改装台"><div class="panel workshop">
    <div class="bench-head">
      <header><span class="kicker">WORKSHOP</span><h1>改装台</h1></header>
      <div class="power-bank">
        <div>${icon('bolt')}电力 <b>${draw} / ${max}</b><span aria-hidden="true">${pips}</span></div>
        <small>${next?'通关 '+next+' 关后电力 +1':awards<6?'集齐 6 枚勋章后电力 +1':'电力已达上限'}</small>
      </div>
      <button class="story-mode" data-act="quick" aria-pressed="${save.quick}">${save.quick?'直接战斗':'播放剧情'}</button>
      <button class="control" data-act="close" aria-label="返回">${icon('close')}</button>
    </div>
    <div class="bench-body">
      <div class="sockets">${tabs}</div>
      <button class="primary preset" data-act="preset">${icon('boost')}一键推荐</button>
      <div class="part-list">${choices}</div>
      <small class="bench-note">每类选一件，免费更换，再点已装部件即可拆下</small>
    </div>
    <button class="contract" data-act="hard" role="switch" aria-checked="${save.hard}">
      <span class="challenge">
        <strong>${icon('skull')}高危委托　${String(save.stage+1).padStart(2,'0')} · ${risk.name}
          <span class="premium">${paid?'本关已领':'达标 '+coin+' +'+bounty(save.stage)}</span>
        </strong>
        <small>${risk.desc}</small>
        <small class="medals">${icon('star')}勋章 ${awards}/${save.bounties.length}　${awards<6?'集齐 6 枚，电力 +1':'勋章奖励已生效，电力 +1'}</small>
      </span>
      <span class="switch-track"><i></i>${save.hard?'已开启':'已关闭'}</span>
    </button>
  </div></section>`
}
