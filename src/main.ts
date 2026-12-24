import '@fontsource/barlow/latin-900.css'
import '@fontsource/barlow-condensed/latin-800-italic.css'
import './style.css'
import { createWorld, type World } from './world'
import { Run, readSave, invest, settle, heroes, stages, trainPrice, starCount } from './game.ts'
import { Sound } from './sound'
import * as ui from './ui'
import { prepareDialogue, mountDialogue, frameDialogue } from './amberDialogue'
import { comic, launch } from './story'
import { exchange, ending } from './dialogue.ts'
import { workshop } from './workshop'
import { fit, loadPreset } from './tactics.ts'
import { introSeconds } from './opening'

const storageKey = 'coastal-run:v1'
const canvas = document.querySelector('canvas')!
const screen = document.querySelector<HTMLElement>('#screen')!
const note = document.querySelector<HTMLElement>('#message')!
const floats = document.querySelector<HTMLElement>('#float')!
const sound = new Sound()
let world:World
let run:Run|undefined
let socket=0
let panel='loading'
let story:string[]=[], line=0, shotTime=0
const reduced=matchMedia('(prefers-reduced-motion:reduce)')
let viewed=0, reward=0, timer=0, routePage=0
let previous=0, acc=0
let unavailable=false, graphicsLost=false
let touch:{x:number;id:number;moved:boolean}|undefined
const save=readSave((()=>{
  try {return localStorage.getItem(storageKey)}
  catch {unavailable=true;return null}
})())
function notify(text:string,ms=1600) {
  clearTimeout(timer)
  note.textContent=text
  timer=window.setTimeout(()=>note.textContent='',ms)
}
function persist() {
  try { localStorage.setItem(storageKey,JSON.stringify(save)) }
  catch { unavailable=true }
  if(unavailable) notify('无法写入本地存档，进度仅在本次打开期间有效',3600)
}
function show(name:string) {
  sound.scene(name)
  panel=name
  document.body.dataset.panel=panel
  touch=undefined
  acc=0
  previous=performance.now()
  floats.replaceChildren()
  note.textContent=''
  switch(name) {
    case 'story': screen.innerHTML=comic(run!,story,line,run!.status==='won');break
    case 'intro': screen.innerHTML=launch;break
    case 'home': world.setChapter(stages[save.stage].chapter);screen.innerHTML=ui.home(save); break
    case 'workshop':screen.innerHTML=workshop(save,socket);break
    case 'crew': screen.innerHTML=ui.crew(save,viewed); break
    case 'routes': screen.innerHTML=ui.routes(save,routePage); break
    case 'help': screen.innerHTML=ui.help(); break
    case 'game': screen.innerHTML=ui.hud(run!);ui.updateHud(run!,world);break
    case 'pause': screen.innerHTML=ui.pause(save,run!);break
    case 'result': screen.innerHTML=ui.result(run!,reward,save);break
    case 'loading':screen.innerHTML=ui.loading;break
  }
  mountDialogue(screen,line,reduced.matches)
}
function tell(lines:string[]) {
  line=0
  story=lines
  world.frame(0,undefined,'cab')
  sound.play('radio')
  show('story')
}
function start(i:number,opening=false) {
  run=new Run(i,save.active,save.ranks[save.active],Math.random,save.ranks,starCount(save),save)
  world.setChapter(run.course.chapter)
  sound.begin(save.active,run.course.chapter)
  if(opening && !save.quick)tell(exchange(run))
  else enterGame()
}
function enterGame(){
  world.frame(0,run)
  show('game')
}
function advance(){
  if(panel!=='story')return
  if(++line<story.length){
    sound.play(line%2?'reply':'driver')
    show('story')
  }else if(run!.status==='won')show('result')
  else if(reduced.matches)enterGame()
  else {
    shotTime=0
    sound.play('ignition')
    world.frame(0,undefined,shotTime)
    show('intro')
  }
}
function move(dir:number){
  if(panel!=='game'||!run)return
  const prior=run.destination
  run.move(dir)
  if(prior!==run.destination)sound.move(dir)
}
function act(action:string) {
  if(graphicsLost||panel==='loading')return
  sound.unlock(save.sound)
  if(action==='left'||action==='right'){move(action==='left'?-1:1);return}
  if(!['audio','advance','start'].includes(action))sound.play('click')
  const [name,key]=action.split('-')
  const i=Number(key)
  switch(name) {
    case 'audio':
      save.sound=!save.sound
      sound.unlock(save.sound)
      sound.play('click')
      persist()
      show(panel)
      break
    case 'fullscreen':
      if(document.fullscreenElement)void document.exitFullscreen()
      else document.documentElement.requestFullscreen().catch(()=>notify('当前浏览器不支持全屏'))
      break
    case 'start': start(save.stage,true);break
    case 'advance': advance();break
    case 'skip':
      if(panel==='story' && run!.status==='won')show('result')
      else if(panel==='story'||panel==='intro')enterGame()
      break
    case 'restart': start(run!.stage);break
    case 'next': {
      const next=Math.min(run!.stage+1,stages.length-1)
      start(next,!save.stars[next])
      break
    }
    case 'pause': if(panel==='game')show('pause');break
    case 'resume': if(panel==='pause')show('game');break
    case 'routes': routePage=stages[save.stage].chapter;show(name);break
    case 'page':
      if(panel==='routes' && i>=0 && i<=stages.at(-1)!.chapter){
        routePage=i
        show('routes')
      }
      break
    case 'help': show(name);break
    case 'home': case 'close': run=undefined;show('home');break
    case 'stage':
      if(i&&!save.stars[i-1])return
      save.stage=i
      persist()
      show('home')
      break
    case 'workshop':
      socket=0
      run=undefined
      show('workshop')
      break
    case 'socket':case 'part':case 'preset':case 'hard':case 'quick': {
      if(panel!=='workshop')return
      const scroll=screen.querySelector('.workshop')?.scrollTop??0
      if(name==='socket')socket=i
      if(name==='part' && !fit(save,i)){
        notify('电力不足 · 可先拆下其他部件')
        return
      }
      if(name==='preset')save.loadout=loadPreset(save)
      if(name==='hard')save.hard=!save.hard
      if(name==='quick')save.quick=!save.quick
      if(name!=='socket')persist()
      show('workshop')
      screen.querySelector('.workshop')!.scrollTop=scroll
      break
    }
    case 'crew':
      viewed=run?.joined.at(-1) ?? save.active
      run=undefined
      show('crew')
      break
    case 'hero':viewed=i;show('crew');break
    case 'deploy':case 'invest': {
      const rank=save.ranks[viewed]
      const hero=heroes[viewed]
      if(!rank)return
      if(name==='invest') {
        if(!invest(save,viewed)){
          notify('还差 '+(trainPrice(rank)-save.gold)+' 金币，战斗结算可获得金币')
          return
        }
        sound.play('upgrade')
      }
      save.active=viewed
      persist()
      show('loading')
      world.select(hero.id).then(()=>{
        world.frame(0)
        show('home')
        notify(hero.name+(name==='deploy'?' 已出战':' 训练完成 · LV.'+ui.two(rank+1)))
      }).catch(fail)
      break
    }
  }
}

screen.addEventListener('click',e=>{
  const button=(e.target as Element).closest('button')
  if(button?.dataset.act)act(button.dataset.act)
})
window.addEventListener('keydown',e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||e.repeat)return
  const code=e.code
  if((code==='Enter'||code==='Space') && e.target instanceof HTMLButtonElement)return
  let action=''
  if(panel==='game'){
    if(code==='ArrowLeft'||code==='KeyA')action='left'
    if(code==='ArrowRight'||code==='KeyD')action='right'
    if(['Escape','KeyP','Space'].includes(code))action='pause'
  } else if(panel==='story'||panel==='intro'){
    if(code==='Escape')action='skip'
    else if(panel==='story'&&(code==='Space'||code==='Enter'))action='advance'
  } else if(panel==='pause'&&['Escape','KeyP','Space'].includes(code))action='resume'
  else if(panel==='home'&&(code==='Space'||code==='Enter'))action='start'
  else if(['help','crew','routes','result','workshop'].includes(panel)&&code==='Escape')action='home'
  if(action){e.preventDefault();act(action)}
})
window.addEventListener('pointerdown',e=>{
  if(panel!=='game'||!e.isPrimary||e.button!==0||(e.target as Element).closest('button'))return
  touch={x:e.clientX,id:e.pointerId,moved:false}
})
window.addEventListener('pointermove',e=>{
  if(touch?.id!==e.pointerId)return
  const dx=e.clientX-touch.x
  if(Math.abs(dx)<Math.min(64,innerWidth*.11))return
  const direction=Math.sign(dx)
  if(!touch.moved || (run && run.lane===run.destination))move(direction)
  touch.moved=true
  touch.x=e.clientX
})
window.addEventListener('pointerup',e=>{
  if(touch?.id!==e.pointerId)return
  if(!touch.moved)move(e.clientX<innerWidth*.5?-1:1)
  touch=undefined
})
window.addEventListener('pointercancel',()=>touch=undefined)
function autoPause(){if(panel==='game')show('pause')}
document.addEventListener('visibilitychange',()=>{sound.visibility(document.hidden);if(document.hidden)autoPause()})
window.addEventListener('blur',autoPause)
canvas.addEventListener('webglcontextlost',e=>{
  e.preventDefault()
  graphicsLost=true
  autoPause()
  notify('画面恢复中…',60000)
})
canvas.addEventListener('webglcontextrestored',()=>{
  graphicsLost=false
  notify('画面已恢复')
  if(panel==='story'||panel==='intro')world.frame(0,undefined,panel==='story'?'cab':shotTime)
  else world.frame(0,run)
})

function feedback(r:Run) {
  for(const e of r.events) {
    if(e.type==='hit') {
      sound.impact(e.first,e.kill,e.crit,e.mod,e.x)
      if(!e.crit)continue
      const [x,y]=world.project(e.x+.43,e.y+.53,e.z)
      const num=document.createElement('b')
      num.style.left=x+'%'
      num.style.top=y+'%'
      num.className='crit'
      num.textContent=String(e.value)
      floats.append(num)
      num.onanimationend=()=>num.remove()
    } else if(e.type==='gateHit'){
      sound.gate(e.value,e.flipped)
    } else if(e.type==='gatePass'){
      if(e.collected && e.value>0){
        sound.boost(e.mod)
        const id=r.rescueTarget
        if(id>=0){
          sound.play('radio')
          save.ranks[id]=r.ranks[id]
          persist()
        }
        ui.showBoost(e.kind,e.value,id,r.ranks[id],e.mod)
      }else if(!e.collected||!e.value)notify(e.collected?'数字归零 · 无强化':'已绕开数字门',850)
    } else if(e.type==='gift'){
      sound.pickup(e.note,e.kind)
      if(e.kind!=='coin') notify(e.text,840)
    } else {
      if(e.type==='hurt'||e.type==='break')document.getElementById('injury')!.classList.toggle('blocked',e.type==='break')
      sound.play(e.type)
      if(e.type!=='alert' && !r.gate)notify(e.text,e.type==='hurt'?470:1050)
    }
  }
  r.events.length=0
}
const step=1/60
let width=0,height=0
function tick(t:number) {
  requestAnimationFrame(tick)
  if(graphicsLost||document.hidden)return
  const dt=Math.min(.1,Math.max(0,(t-previous)/1000))
  previous=t
  const resize=innerWidth!==width||innerHeight!==height
  width=innerWidth
  height=innerHeight
  if(panel==='game'&&run) {
    acc+=dt
    while(acc>=step && run.status==='running'){
      run.step(step)
      acc-=step
    }
    world.frame(dt,run)
    if(run.gate && note.textContent)note.textContent=''
    feedback(run)
    ui.updateHud(run,world)
    sound.score(run.phase,run.wave,run.travel)
    if(run.status!=='running'){
      reward=settle(save,run)
      persist()
      sound.play(run.status)
      if(!save.quick && run.status==='won' && run.stage===stages.length-1)tell(ending(run))
      else show('result')
    }
  }else if(panel==='home')world.frame(dt)
  else if(panel==='story'){
    world.frame(dt,undefined,'cab')
    frameDialogue(dt,resize)
  }
  else if(panel==='intro'){
    const prev=shotTime
    shotTime+=dt
    if(shotTime>=introSeconds||reduced.matches)return enterGame()
    if(prev<1.32 && shotTime>=1.32)sound.play('sweep')
    if(prev<2.69 && shotTime>=2.69)sound.play('rush')
    const style=(screen.firstElementChild as HTMLElement).style
    const peak=(c:number,w:number)=>Math.max(0,1-Math.abs(shotTime-c)/w)
    style.setProperty('--speed',String(.66*peak(.55,.55)+.85*peak(2.04,.67)+.65*peak(3.03,.52)))
    style.setProperty('--stretch',String(1+.06*Math.sin(shotTime*23)))
    style.setProperty('--bars',Math.min(9,(introSeconds-shotTime)*13)+'vh')
    world.frame(dt,undefined,shotTime)
  }else if(resize)world.frame(0,run)
}
function fail(err:unknown) {
  console.error(err)
  panel='loading'
  screen.innerHTML='<section class="modal"><div class="panel"><h2>场景加载失败</h2><p>请检查本地服务、资源文件与 WebGL 2 支持。</p><button class="primary">重新载入</button></div></section>'
  screen.querySelector('button')!.onclick=()=>location.reload()
}
show('loading')
if(save.sound)void sound.prepare()
createWorld(canvas,heroes[save.active].id).then(w=>{
  world=w
  if(heroes[save.active].id==='amber'&&!reduced.matches)prepareDialogue()
  w.frame(0)
  show('home')
  if(unavailable)notify('本地存储不可用，进度仅本次有效')
  requestAnimationFrame(tick)
}).catch(fail)
