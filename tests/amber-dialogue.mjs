// Build first, then node tests/amber-dialogue.mjs [dist]. Add --smoke to exercise
// the clock, dialogue and sound without saving the whole movie. --60 captures
// both half-steps, so a half-speed close-up plays at 30 unique poses per second.
import { chromium } from 'playwright-core'
import { preview } from 'vite'
import assert from 'node:assert/strict'
import { access, mkdir, open, rm, writeFile } from 'node:fs/promises'
import { spawn, execFileSync } from 'node:child_process'
import { once } from 'node:events'
import { join, resolve } from 'node:path'

const smoke=process.argv.includes('--smoke')
const steps=process.argv.includes('--60')?2:1
const dist=resolve(process.argv.slice(2).find(x=>!x.startsWith('--'))||'dist')
const dir=join('playtest-output','amber-dialogue',...(smoke?['smoke']:steps===2?['60fps']:[]))
const at=name=>join(dir,name)
await access(join(dist,'index.html'))
await mkdir(dir,{recursive:true})
const width=1280,height=720,fps=30*steps,frames=fps*30
const driverFrames=75*steps,replyFrames=145*steps
const pair=driverFrames+replyFrames,storyEnd=pair*3
const lines=['后面那只僵尸！爪子离她的腿远点！','砰！解决了。你盯着后视镜看多久了？',
  '僵尸？才两秒。你的腿？从上车起。','色狼！眼睛朝前！把车对准红门！',
  '坐稳了，油门到底！咱们冲出僵尸群！','我把负数打成正数，你就穿过蓝门！']
const starts=lines.map((_,i)=>Math.floor(i/2)*pair+(i%2?driverFrames:0))
const probe=new Set([1,6,14,20,26,35,44,56,70,84,96,109,122,138,144])
const introAndGame=new Map([[storyEnd+41*steps,'intro'],[storyEnd+90*steps,'launch'],[frames-12*steps,'drive']])
const report={width,height,fps,frames,storyEnd,lines:[],landscape:[],portrait:[],errors:[]}
const server=await preview({configFile:false,build:{outDir:dist},preview:{host:'127.0.0.1',port:0,open:false},logLevel:'error'})
const ff=(...args)=>execFileSync('ffmpeg',['-loglevel','error','-y',...args])
let browser,encoder
try {
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-frame-rate-limit','--disable-gpu-vsync']})
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,reducedMotion:'no-preference'})
  const errors=report.errors
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  page.on('console',m=>{if(m.type()==='error'||m.text().includes('Audio unavailable'))errors.push(m.text().slice(0,260))})

  await page.addInitScript(({fps,frames})=>{
    localStorage.setItem('coastal-run:v1',JSON.stringify({sound:true}))
    let seed=70701
    Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32)
    let queue=new Map(),serial=0,frame=0,start=0
    const offsets=new WeakMap()
    const time=()=>frame*1000/fps
    performance.now=time
    window.requestAnimationFrame=fn=>{queue.set(++serial,fn);return serial}
    window.cancelAnimationFrame=id=>queue.delete(id)
    window.resetClock=()=>{start=frame}
    // Give the real game its usual audio graph, but schedule it on the same
    // clock as requestAnimationFrame. No sound is played on the host.
    const decode=BaseAudioContext.prototype.decodeAudioData
    window.decoded=0
    BaseAudioContext.prototype.decodeAudioData=async function(...args){
      const b=await decode.apply(this,args)
      ++window.decoded
      return b
    }
    window.AudioContext=class extends OfflineAudioContext{
      constructor(){super(2,48000*frames/fps,48000);window.recordAudio=this}
      get currentTime(){return (frame-start)/fps}
      get state(){return 'running'}
    }
    window.finishAudio=async()=>{
      const rendered=await window.recordAudio.startRendering()
      const l=rendered.getChannelData(0),r=rendered.getChannelData(1)
      let peak=0,energy=0
      for(let i=0;i<l.length;i++){
        peak=Math.max(peak,Math.abs(l[i]),Math.abs(r[i]))
        energy+=l[i]**2+r[i]**2
      }
      window.audioBlock=(pos,n)=>{
        const count=Math.min(l.length-pos,n)
        const both=new Float32Array(count*2)
        for(let i=0;i<count;i++){
          both[2*i]=l[pos+i];both[2*i+1]=r[pos+i]
        }
        const bytes=new Uint8Array(both.buffer)
        let encoded=''
        for(let i=0;i<bytes.length;i+=32768)encoded+=String.fromCharCode(...bytes.subarray(i,i+32768))
        return btoa(encoded)
      }
      return {rate:rendered.sampleRate,length:l.length,rms:Math.sqrt(energy/(l.length*2)),peak,decoded:window.decoded}
    }
    // Probe actual live texture pixels immediately after the game tick,
    // before the WebGL backbuffer is discarded by the compositor.
    function inspect(){
      const cvs=document.querySelector('.ink-panel canvas.amber-live')
      if(!cvs)return null
      const gl=cvs.getContext('webgl2')
      if(!gl||gl.isContextLost())throw Error('Live WebGL context missing')
      const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight
      const data=new Uint8Array(w*h*4)
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,data)
      let hash=2166136261,count=0,x0=w,y0=h,x1=0,y1=0
      for(let y=0;y<h;y+=3)for(let x=0;x<w;x+=3){
        const i=4*((h-1-y)*w+x)
        if(data[i+3]<32)continue
        count++
        x0=Math.min(x,x0);y0=Math.min(y,y0);x1=Math.max(x,x1);y1=Math.max(y,y1)
        hash=Math.imul(hash^(data[i]|data[i+1]<<8|data[i+2]<<16|data[i+3]<<24),16777619)
      }
      const rect=cvs.getBoundingClientRect()
      return {w,h,hash:hash>>>0,count,bounds:[x0,y0,x1,y1],rect:[rect.left,rect.top,rect.width,rect.height].map(Math.round)}
    }
    window.draw=(n,probe)=>{
      for(let i=0;i<n;i++){
        frame++
        const current=queue;queue=new Map()
        current.forEach(fn=>fn(time()))
        for(const anim of document.getAnimations()){
          if(!offsets.has(anim)){offsets.set(anim,frame);anim.pause()}
          anim.currentTime=(frame-offsets.get(anim))*1000/fps
        }
      }
      return {panel:document.body.dataset.panel,live:probe?inspect():null}
    }
  },{fps,frames})

  const cdp=await page.context().newCDPSession(page)
  const capture=async name=>{
    const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:96,optimizeForSpeed:true})
    const jpg=Buffer.from(data,'base64')
    if(name)await writeFile(at(name+'.jpg'),jpg)
    return jpg
  }
  const click=act=>page.locator('[data-act="'+act+'"]').first().click({timeout:60000})
  const ready=()=>page.evaluate(async()=>{
    await document.fonts.ready
    await Promise.all([...document.images].map(img=>img.decode()))
  })
  const draw=(n=1,check=false)=>page.evaluate(([n,check])=>window.draw(n,check),[n,check])
  async function checkLine(i){
    const info=await page.evaluate(()=>{
      const line=document.querySelector('.line'),speaker=document.querySelector('.speaker')
      const rect=line.getBoundingClientRect()
      return {speaker:speaker.textContent.trim(),line:line.textContent.trim(),visible:rect.left>=0&&rect.right<=innerWidth&&rect.top>=0&&rect.bottom<=innerHeight}
    })
    assert.equal(info.line,lines[i])
    assert.equal(info.speaker,i%2?'琥珀':'司机 · 你')
    assert.ok(info.visible,'Line clipped '+i)
    return info
  }
  await page.goto(server.resolvedUrls.local[0])
  await page.locator('.home').waitFor({timeout:90000})
  await ready()
  await page.waitForFunction(()=>window.decoded>=4,null,{timeout:60000,polling:50})
  await draw(12*steps)
  if(!smoke){
    encoder=spawn('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-f','image2pipe','-vcodec','mjpeg','-i','-','-an',
      '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4',
      '-crf','15','-preset','veryfast','-movflags','+faststart',at('silent.mp4')],{stdio:['pipe','ignore','inherit']})
  }
  const exit=encoder&&once(encoder,'exit')
  await page.evaluate(()=>window.resetClock())
  let line=0,firstGame=-1
  for(let i=0;i<frames;i++){
    if(starts.includes(i)||i===storyEnd){
      line=starts.indexOf(i)
      await click(i===0?'start':'advance')
      await ready()
      console.log('frame',i,'line',line+1)
    }
    const offset=line>=0?(i-starts[line]+1)/steps-1:-1
    const liveFrame=line>0&&line%2===1&&probe.has(offset)
    const {panel,live}=await draw(1,liveFrame)
    if(i<storyEnd){
      assert.equal(panel,'story')
      if(offset===24)report.lines.push({frame:starts[line],...await checkLine(line)})
      if(liveFrame)report.landscape.push({line,offset,...live})
    }else if(panel==='game'){
      if(firstGame===-1)firstGame=i
    }else assert.equal(panel,'intro')
    const name=offset===30?'line-'+(line+1):offset===7&&line%2===1?'enter-'+(line+1):introAndGame.get(i)
    if(!smoke||name){
      const jpeg=await capture(name)
      if(encoder&&!encoder.stdin.write(jpeg))await once(encoder.stdin,'drain')
    }
  }
  if(encoder){
    encoder.stdin.end()
    assert.equal((await exit)[0],0)
  }
  report.firstGame=firstGame
  assert.ok(Math.abs(firstGame-(storyEnd+108*steps))<=1,'Unexpected intro length')
  assert.equal(await page.locator('.vitals b').first().textContent(),'AMBER')
  assert.equal(await page.locator('canvas.amber-live').count(),0)
  assert.equal(await page.locator('#wave').innerText(),'巡航')
  const sound=report.sound=await page.evaluate(()=>window.finishAudio())
  assert.equal(sound.length,48000*frames/fps)
  assert.ok(sound.rms>.01&&sound.peak>.1,'Missing soundtrack')
  console.log('audio',sound)
  if(!smoke){
    const file=await open(at('mix.f32'),'w')
    try {
      const n=144000
      for(let i=0;i<sound.length;i+=n){
        const encoded=await page.evaluate(([i,n])=>window.audioBlock(i,n),[i,n])
        await file.writeFile(Buffer.from(encoded,'base64'))
      }
    }finally{await file.close()}
  }

  // A fresh narrow viewport exercises the alternate layout and the skip path.
  await page.setViewportSize({width:390,height:844})
  await page.reload()
  await page.locator('.home').waitFor({timeout:90000})
  await ready();await draw(12*steps)
  await click('start')
  for(let i=0;i<6;i++){
    if(i)await click('advance')
    await ready()
    const {panel,live}=await draw(31*steps,i%2===1)
    assert.equal(panel,'story')
    report.portrait.push({line:i,...await checkLine(i),live})
    if(i===0||i%2===1)await capture('portrait-'+(i+1))
  }
  await click('skip')
  assert.equal((await draw()).panel,'game')
  assert.equal(await page.locator('canvas.amber-live').count(),0)
  assert.deepEqual(errors,[])
} finally {
  if(encoder&&encoder.exitCode===null)encoder.kill()
  await browser?.close()
  await server.close()
  await writeFile(at('review.json'),JSON.stringify(report,null,2))
}
if(!smoke){
  ff('-i',at('silent.mp4'),'-f','f32le','-ar','48000','-ac','2','-i',at('mix.f32'),
    '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-af','afade=t=out:st=29.75:d=0.25',
    '-movflags','+faststart',at('opening.mp4'))
  // Re-time the real rendered replies. No interpolation or generated in-betweens.
  ff('-i',at('silent.mp4'),'-an','-vf',`select='lt(n,${storyEnd})*gte(mod(n,${pair}),${driverFrames})',crop=648:720:0:0,scale=972:1080:flags=lanczos,setpts=2*N/(${fps}*TB)`,
    '-r',String(fps/2),'-c:v','libx264','-threads','4','-crf','15','-preset','veryfast','-movflags','+faststart',at('closeup.mp4'))
  await Promise.all([rm(at('mix.f32')),rm(at('silent.mp4'))])
}
if(report.landscape.some(s=>s.count!==undefined)||!smoke){
  for(const i of [1,3,5]){
    const points=report.landscape.filter(s=>s.line===i&&s.offset>=44)
    assert.ok(points.every(s=>s.count>500),'No visible portrait on line '+(i+1))
    assert.ok(new Set(points.map(s=>s.hash)).size>=5,'Static portrait on line '+(i+1))
    assert.ok(report.portrait[i].live?.count>500,'Portrait missing on mobile line '+(i+1))
  }
}
console.log('PASS dialogue, camera, driving, mobile layout and skip',dir)
