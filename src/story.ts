import type { Run } from './game'
import { asset } from './resource'
import { icon } from './art'
import './story.css'

const skip=`<button class="skip" data-act="skip">跳过${icon('boost')}</button>`
export function comic(r:Run,script:string[],index:number,finale=false){
  const driver=index%2===0
  const hero=r.hero
  const last=index===script.length-1
  return `<section class="comic ${driver?'pov':hero.id==='amber'?'reply amber':'reply'} page-${index}" style="--hero:${hero.color}">
    <div class="halftone"></div>
    ${driver?`<img class="driver-portrait" alt="司机" src="${asset('/riders/driver-front.webp')}">`
      :`<div class="ink-panel"><div class="rays"></div>
      ${hero.id==='amber'
        ?`<div class="amber-portrait" role="img" aria-label="琥珀"><img alt="" src="${asset('/riders/amber-dialogue.webp')}"></div>`
        :`<img alt="${hero.name}" src="${asset('/riders/'+hero.id+'-full.webp')}">`}</div>`}
    <div class="streaks"></div>
    <div class="chapter"><b>${String(r.stage+1).padStart(2,'0')}</b>${finale?'尾声':r.course.name}</div>
    <div class="bubble" aria-live="polite">
      <span class="speaker">${driver?'司机 · 你':hero.name}</span>
      <div class="line">${script[index]}</div>
    </div>
    <div class="paging">${script.map((_,i)=>`<i class="${i===index?'here':i<index?'past':''}"></i>`).join('')}</div>
    <button class="read" data-act="advance"><span>${!last?'点击继续':finale?'查看结算':'踩下油门'}${icon(last&&!finale?'boost':'right')}</span></button>
    ${skip}
  </section>`
}
export const launch=`<section class="launch-shot"><div class="streaks"></div>${skip}</section>`
