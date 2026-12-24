// pnpm build && node tests/close-video.mjs [--story]. Capture at 30 fps.
// --story advances the six comic pages and follows the lane prompts.
// Without it, skip the opening to check the three camera views at launch.
import {chromium} from 'playwright-core'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {pathToFileURL} from 'node:url'
import {writeFile,mkdtemp,rm,mkdir} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
const temp=await mkdtemp(join(tmpdir(),'maid-shot-'))
const preview=process.argv.includes('--preview')
const story=process.argv.includes('--story')
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
const p=await b.newPage({viewport:{width:1280,height:720},offline:true})
p.on('pageerror',console.error)
await p.addInitScript(story=>{
 let queue=[],t=0
 performance.now=()=>t
 window.requestAnimationFrame=f=>queue.push(f)
 // Schedule the game's own Web Audio graph on the same clock as the frames.
 window.AudioContext=class extends OfflineAudioContext{
   constructor(){super(1,48000*120,48000);window.mix=this}
   get currentTime(){return t/1000}
   get state(){return 'running'}
   createBufferSource(){
     const src=super.createBufferSource(),start=src.start.bind(src)
     src.start=(when=this.currentTime)=>start(when)
     return src
   }
 }
 let last='',age=0,delay=0
 const started=new WeakMap()
 const click=name=>document.querySelector('[data-act="'+name+'"]')?.click()
 window.step=i=>{
   t=1000*(i+1)/30
   const callbacks=queue;queue=[]
   callbacks.forEach(f=>f(t))
   const panel=document.body.dataset.panel
   const text=id=>document.getElementById(id)?.textContent||''
   const state=panel+text('wave')+(document.querySelector('.speaker')?.textContent??'')
   if(last!==state){age=0;last=state}
   age++
   if(panel==='story' && age===78)click('advance')
   if(panel==='result'&&age===66)click(document.querySelector('[data-act=next]')?'next':'restart')
   if(panel==='game'){
     const hint=text('danger')||text('hint')
     if(!story&&(i===69||i===106))click('right')
     else if(!story&&(i===141||i===164))click('left')
     else if(i>174 && /(^←|→$)/.test(hint) && ++delay>=9){
       click(hint.startsWith('←')?'left':'right');delay=0
     }
   }
   // Keep comic lettering, crit numbers and reward bursts on the same clock.
   for(const animation of document.getAnimations()){
     if(!started.has(animation)){
       started.set(animation,t)
       animation.pause()
     }
     animation.currentTime=t-started.get(animation)
   }
   return state
 }
},story)
await p.goto(pathToFileURL('dist/女仆射击.html').href+'?shot=close')
await p.locator('.home').waitFor({timeout:100000})
await p.evaluate(()=>document.fonts.ready)
await p.keyboard.press('Enter')
if(!story)await p.keyboard.press('Escape')
const cdp=await p.context().newCDPSession(p)
const video=join(temp,'clip.mp4'),audio=join(temp,'track.raw')
const encode=args=>spawn('ffmpeg',['-loglevel','error','-y',...args],{stdio:['pipe','ignore','inherit']})
const enc=preview?null:encode(['-framerate','30','-f','image2pipe','-vcodec','mjpeg','-i','-','-c:v','libx264','-threads','4','-crf','17','-preset','veryfast','-pix_fmt','yuv420p',video])
let last=''
for(let i=0;i<(preview?139:3600);i++){
 const state=await p.evaluate(n=>window.step(n),i)
 if(state!==last||i%300===0)console.log(i,state,new Date().toISOString())
 last=state
 if(preview&&![31,96,137].includes(i))continue
 const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:94,optimizeForSpeed:true})
 const jpg=Buffer.from(data,'base64')
 if(preview)await writeFile('/tmp/lens'+i+'.jpg',jpg)
 else if(!enc.stdin.write(jpg))await once(enc.stdin,'drain')
}
if(enc){
 enc.stdin.end()
 if((await once(enc,'exit'))[0])throw Error('video')
 const raw=await p.evaluate(async()=>{
   const pcm=(await window.mix.startRendering()).getChannelData(0)
   const bytes=new Uint8Array(pcm.buffer)
   let out=''
   for(let i=0;i<bytes.length;i+=32768)out+=String.fromCharCode(...bytes.subarray(i,i+32768))
   return btoa(out)
 })
 await writeFile(audio,Buffer.from(raw,'base64'))
 await mkdir('releases',{recursive:true})
 const mux=encode(['-i',video,'-f','f32le','-ar','48000','-ac','1','-i',audio,'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',story?'releases/女仆射击-1.9-数字门救援.mp4':'releases/女仆射击-横版近景-两分钟.mp4'])
 if((await once(mux,'exit'))[0])throw Error('audio')
 await rm(temp,{recursive:true})
}
}finally{await b.close()}
