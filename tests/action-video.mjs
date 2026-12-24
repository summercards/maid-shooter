// Default: stage 19 high-risk run. STAGE=1 records the original fresh start.
// STAGE=1 CAPTURE_DIR=/tmp/beat23 node --experimental-strip-types tests/action-video.mjs
// CAPTURE_DIR chooses the output folder. Render one stage against a fixed clock. Keep the sound event log separate
// so the production mixer can render in stereo without dropped video frames.
import {chromium} from 'playwright-core'
import {build,preview} from 'vite'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {cp,realpath,symlink,writeFile,mkdtemp,mkdir,rm} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import {simulate} from '../tools/campaign-report.mjs'
import {loadPreset} from '../src/tactics.ts'
import {Run,readSave} from '../src/game.ts'
import {exchange} from '../src/dialogue.ts'
const stage=Number(process.env.STAGE??19)-1,fps=30,output=resolve(process.env.CAPTURE_DIR??'/tmp/beat23')
assert.ok(stage===18||stage===0,'Use STAGE=1 for the opening or STAGE=19 for the high-risk run')
await mkdir(output,{recursive:true})
const src=await realpath(await mkdtemp(join(tmpdir(),'action-source-')))
await cp('src',join(src,'src'),{recursive:true})
await cp('index.html',join(src,'index.html'))
await symlink(resolve('node_modules'),join(src,'node_modules'))
await symlink(resolve('public'),join(src,'public'))
const profile=stage===0?readSave(null):simulate()[stage].profile
if(stage===18){
  profile.loadout=loadPreset(profile)
  profile.hard=true
}
profile.sound=true
const {active:hero}=profile
const lines=exchange(new Run(stage,hero,profile.ranks[hero],()=>.5,profile.ranks))
if(stage===0){
  assert.equal(lines.length,6)
  assert.match(lines[3],/对准红门/)
  assert.match(lines[5],/负数打成正数.*穿过蓝门/)
}
console.log(profile.stage,profile.ranks,profile.loadout)
const capture={
  name:'event-recorder',enforce:'pre',
  transform(code,id) {
    if(id.endsWith('/src/sound.ts'))return `
      export class Sound {
        constructor(){
          return new Proxy(this,{get:(obj,key)=> (...args)=>{
            if(['play','move','impact','gate','boost','score','pickup'].includes(key))window.events.push([performance.now()/1000,key,...args])
          }})
        }
      }
    `
    if(!id.endsWith('/src/main.ts'))return
    return code
      .replace(',Math.random,save.ranks',',window.roadRandom,save.ranks')
      .replace('createWorld(canvas,heroes[save.active].id).then',';(location.search==="?check"?Promise.resolve({frame(){},setChapter(){},project(){return [0,0]}}):createWorld(canvas,heroes[save.active].id)).then')
  }
}
await build({configFile:false,root:src,plugins:[capture],logLevel:'error',build:{copyPublicDir:false}})
for(const dir of ['fonts','horde','street','riders','mark.svg'])await symlink(resolve('public',dir),join(src,'dist',dir))
const server=await preview({root:src,configFile:false,preview:{host:'127.0.0.1',port:0,open:false},logLevel:'error'})
let browser
async function record(){
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-frame-rate-limit','--disable-gpu-vsync']})
  const p=await browser.newPage({viewport:{width:1280,height:720},reducedMotion:'no-preference'})
  const errors=[]
  p.on('pageerror',e=>{console.error(e);errors.push(e)})
  p.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,150))})
  await p.addInitScript(({profile,fps})=>{
    localStorage.setItem('coastal-run:v1',JSON.stringify(profile))
    window.events=[]
    window.comic=[]
    const seeded=seed=>()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32)
    Math.random=seeded(23)
    window.roadRandom=seeded(1248)
    let queue=[],t=0,age=0,previous='',wait=0,lane=-1,serial=100000
    const clock=new Map(),begins=new WeakMap()
    const click=name=>document.querySelector('[data-act="'+name+'"]').click()
    performance.now=()=>t
    window.requestAnimationFrame=f=>queue.push(f)
    window.begin=()=>{
      window.setTimeout=(fn,ms=0)=>{clock.set(++serial,{fn,until:t+ms});return serial}
      window.clearTimeout=id=>clock.delete(id)
      click('start')
    }
    window.advance=(i,check=false)=>{
      t=i*1000/fps
      for(const [key,{fn,until}] of clock)if(until<=t){clock.delete(key);fn()}
      const callbacks=queue;queue=[]
      callbacks.forEach(f=>f(t))
      const text=id=>document.getElementById(id)?.textContent||''
      const panel=document.body.dataset.panel
      const state=panel+text('wave')+(document.querySelector('.speaker')?.textContent??'')
      if(state!==previous){age=0;previous=state}
      age++
      if(panel==='story' && age===1)window.comic.push(document.querySelector('.comic .line').innerHTML)
      if(panel==='story' && age===64)click('advance')
      if(panel==='game'){
        const fork=document.querySelector('#radar .fork')
        const hint=text('danger')||text('hint')
        const dir=fork?Math.sign(Math.round((parseFloat(fork.style.left)-50)/30)-lane):hint.startsWith('←')?-1:hint.endsWith('→')?1:0
        if(dir&&++wait>=12){click(dir>0?'right':'left');lane+=dir;wait=0}
        if(!dir)wait=0
      }
      if(!check)for(const anim of document.getAnimations()){
        if(!begins.has(anim)){begins.set(anim,t);anim.pause()}
        anim.currentTime=t-begins.get(anim)
      }
      return panel==='result'&&age>=105?'done':state
    }
  },{profile,fps})
  async function begin(check){
    await p.goto(server.resolvedUrls.local[0]+(check?'?check':''))
    await p.locator('.home').waitFor({timeout:70000})
    await p.evaluate(()=>window.begin())
    assert.equal(await p.locator('.comic .line').innerHTML(),lines[0])
    await p.evaluate(async()=>{await document.fonts.ready;await Promise.all(Array.from(document.images,img=>img.decode()))})
  }
  await begin(true)
  const preliminary=await p.evaluate(()=>{
    for(let i=0;i<6000;i++)if(window.advance(i,true)==='done')return {events:window.events,comic:window.comic,frames:i+1}
    throw new Error(document.body.dataset.panel+' timeout')
  })
  const {frames,events}=preliminary
  assert.deepEqual(preliminary.comic,lines)
  assert.ok(events.some(e=>e[1]==='play'&&e[2]==='ignition'))
  console.log(frames,frames/fps,events.filter(e=>e[1]==='boost'||e[1]==='play'))
  assert.deepEqual(events.filter(e=>e[1]==='boost'&&e[2]).map(e=>e[2]),stage===0?[]:['blast','frost','mark'])
  assert.equal(events.filter(e=>e[1]==='gate'&&e[3]).length,6)
  assert.equal(events.filter(e=>e[1]==='boost').length,6)
  assert.equal(events.filter(e=>e[1]==='pickup').length,30)
  assert.ok(events.some(e=>e[2]==='won'))
  await writeFile(join(output,'pre-events.json'),JSON.stringify({fps,frames,stage,hero,events}))
  const shots=new Set([30,90,285,350,500,710,1460,2160,frames-184,frames-43])
  if(stage===0){
    // Use phase transitions from this exact run. Leave extra samples on
    // either side of gate one to check distant packs as the road opens.
    const spans={}
    let prev=''
    for(const [sec,method,event,wave] of events){
      const frame=Math.round(sec*fps)
      if(method==='play' && ['ignition','alert','won'].includes(event))shots.add(frame+18)
      if(method!=='score'||event===prev)continue
      prev=event
      spans[event+'-'+wave]=frame
      const offsets=event==='gate'?[-45,-1,0,24,72]:
        event==='combat'&&wave===1?[-50,-24,-6,-1,0,1,8,15,23,32,45,60,75,90,120,180,240,300]:
        event==='supply'?[-36,-1,0,20,52,90]:
        event==='boss'?[-30,-1,0,12,24,45,75,120]:[0,15,60]
      for(const delta of offsets)shots.add(frame+delta)
    }
    lines.forEach((_,i)=>shots.add(64*i+30))
    assert.equal(Object.keys(spans).filter(k=>k.startsWith('combat-')).length,6)
    assert.ok(Object.keys(spans).some(k=>k.startsWith('boss-')))
    await writeFile(join(output,'shots.json'),JSON.stringify({fps,spans,frames:[...shots].sort((a,b)=>a-b)},null,2))
    console.log('Verified original opening',preliminary.comic,'phase frames',spans)
  }
  if(process.argv.includes('--check')){console.log('Timeline verified');return}
  await begin(false)
  const cdp=await p.context().newCDPSession(p)
  const enc=spawn('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-f','image2pipe','-vcodec','mjpeg','-i','-','-an','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4','-crf','17','-preset','veryfast','-movflags','+faststart',join(output,'silent.mp4')],{stdio:['pipe','ignore','inherit']})
  const exit=once(enc,'exit')
  let last='',state
  for(let i=0;i<frames;i++){
    state=await p.evaluate(n=>window.advance(n),i)
    if(state!==last||i%150===0)console.log(i,state,new Date().toISOString())
    last=state
    const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:94,optimizeForSpeed:true})
    const jpg=Buffer.from(data,'base64')
    if(shots.has(i))await writeFile(join(output,'shot'+i+'.jpg'),jpg)
    if(!enc.stdin.write(jpg))await once(enc.stdin,'drain')
  }
  enc.stdin.end()
  const actual=await p.evaluate(()=>window.events)
  await writeFile(join(output,'events.json'),JSON.stringify({fps,frames,stage,hero,events:actual}))
  assert.equal((await exit)[0],0)
  assert.equal(state,'done')
  assert.deepEqual(errors,[])
  assert.deepEqual(await p.evaluate(()=>window.comic),lines)
  assert.deepEqual(actual,events)
  console.log('Finished',frames,'frames')
}
try{
  await record()
}finally{
  await browser?.close()
  await server.close()
  await rm(src,{recursive:true,force:true})
}
