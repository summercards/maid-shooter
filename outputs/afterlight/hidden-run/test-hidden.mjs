import {chromium} from 'playwright'
import {mkdir,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
const movie=process.argv.includes('movie'),check=process.argv.includes('check')
const out=movie?(process.env.OUT||'review'):check?'.test/b':'.test/a',w=movie?1280:896,h=movie?720:504
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--disable-background-timer-throttling','--enable-unsafe-swiftshader']})
const errors=[],log=[],kbS=check?'ArrowDown':'s',file=new URL('Afterlight-Secret-Race.html?verify'+(check?'':'&hud=0'),import.meta.url)
let ff,ffDone
try{
 const p=await browser.newPage({offline:true,viewport:{width:w,height:h}})
 p.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID')){if(errors.length<4)console.error(m.text().slice(-1800));errors.push(m.text())}})
 p.on('pageerror',e=>{console.log(String(e).slice(0,480));errors.push(e.message)})
 p.on('request',r=>{if(!/^(file|blob|data):/.test(r.url()))errors.push(r.url())})
 await p.addInitScript(()=>{
   const raf=requestAnimationFrame.bind(window)
   window.requestAnimationFrame=fn=>window.inspectJourney?(fn.name&&fn.length===1?window.drawRace=fn:raf(fn)):raf(fn)
   window.advance=(n,dt)=>{
     window.localT??=performance.now()
     for(let i=0;i<n;i++){localT+=dt*1000;drawRace(localT)}
     return inspectJourney()
   }
 })
 await p.goto(file.href)
 await p.waitForFunction(()=>!!window.drawRace,null,{polling:200,timeout:120000})
 await p.waitForTimeout(550)
 const step=(n,dt=.1)=>p.evaluate(([n,dt])=>advance(n,dt),[n,dt])
 const kb=p.keyboard
 await step(12);await kb.down('w');const near=await step(84,1/30);await kb.up('w')
 assert(near.race.near)
 await kb.press('e');await step(73);await kb.down(kbS)
 if(movie){
   ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',out+'/reverse.mp4'],{stdio:['pipe','ignore','inherit']})
   ffDone=once(ff,'exit')
 }
 await p.exposeFunction('save',async(b64,name)=>{
   const b=Buffer.from(b64.split(',')[1],'base64')
   if(name)await writeFile(out+'/'+name+'.jpg',b)
   if(movie&&!name&&!ff.stdin.write(b))await once(ff.stdin,'drain')
 })
 if(check){
   const q=await step(75,.1)
   assert.equal(q.race.hidden,'rail');await kb.up(kbS);await step(60,.1)
   const a=(await step(3)).race,b=(await step(9)).race
   assert.equal(a.speed,0);assert.equal(a.underground,b.underground);console.log('coast to stop OK',a.underground)
   assert(await p.locator('#gauge').isVisible())
   await kb.press('p');assert((await step(12)).paused)
   assert.equal((await step(2)).race.underground,b.underground)
   await kb.press('p');await step(2)
   await kb.down('ArrowDown');const moved=await step(13);await kb.up('ArrowDown')
   assert(moved.race.underground>b.underground+4)
   await p.mouse.move(453,398);await p.mouse.down();await p.mouse.move(453,158,{steps:14})
   const view=await step(2);await p.mouse.up()
   assert(Math.abs(view.rotation[0]-moved.rotation[0])>.1)
   console.log('HUD, pause, resume, rear throttle, upward view OK')
   await kb.press('t');assert.equal((await step(2)).race.hidden,null)
   await kb.down(kbS);await step(31)
 }
 const result=await p.evaluate(async(movie)=>{
   const canvas=document.getElementById('view')
   const marks=[8.8,9.4,10,11.4,13,14.4,17.8,20.4,25,28.3,31.7,34,36.7,38.1,41.5,44,47,50,53,57.5,58.9,59.8,60.7,61.7,62.5,64.7,66,67.6,69,71.55,73.5,75,77,79,80.4,82.7,84.2,86,88,90.2,91,94,98,101.7,102.68,103.8,105.45,107,111,114,115.6,117,118.85,120.45,122.8,126.96,128.4,130.6,132]
   const log=[],audio=[]
   let run=0,done=false,won=false,key=false,passed=false
   const dt=movie?1/24:.167
   for(let j=0;j<150/dt;j++){
     const {mode,race:r,position}=advance(1,dt)
     if(mode==='idle'){done=true;await save(canvas.toDataURL('image/jpeg',.91),'van');break}
     if(movie)audio.push([j,r.film||0,r.s,r.speed,r.rpm,r.stage])
     if(!position.every(Number.isFinite))throw Error('camera invalid at '+r.film)
     const encoded=movie?canvas.toDataURL('image/jpeg',.93):null
     if(movie)await save(encoded,null)
     if(r.hidden){
       if(r.key)key=true
       if(r.won)won=true
       if(r.passed)passed=true
       if(r.film>=marks[run]){
         const name='f'+('0'+run).slice(-2)
         await save(encoded||canvas.toDataURL('image/jpeg',.95),name)
         log.push({name,frame:j,t:r.film,stage:r.stage,s:r.s,v:r.speed,position,car:r.position,key:r.key,won:r.won,passed:r.passed})
         run++
       }
     }
     if(r.stage==='eliminated')throw Error('eliminated')
   }
   return {audio,log,done,won,key,passed,gl:canvas.getContext('webgl2').getError()}
 },movie)
 await kb.up(kbS)
 if(movie){ff.stdin.end();assert.equal((await ffDone)[0],0)}
 if(movie){await writeFile(out+'/telemetry.json',JSON.stringify(result.audio));delete result.audio}
 await writeFile(out+'/run.json',JSON.stringify(result,null,2))
 console.log(result.log.length,'poses. van',result.done,'finish',result.passed,'key',result.key,'score',result.won,'GL',result.gl,'console errors',errors.length)
 assert(result.done&&result.passed&&result.key&&result.won)
 if(check){await kb.press('e');assert.equal((await step(2)).mode,'wear');console.log('back in van, headset reusable')}
 assert.equal(result.gl,0);assert.equal(errors.length,0)
}finally{if(ff&&!ff.stdin.writableEnded)ff.stdin.end();await browser.close()}