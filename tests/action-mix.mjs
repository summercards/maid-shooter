// Render the production audio graph at the exact timestamps captured by
// action-video.mjs, independently of how long the GPU took to draw each frame.
import { chromium } from 'playwright-core'
import { createServer } from 'vite'
import { readFile,open,mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import assert from 'node:assert/strict'
const dir=process.env.CAPTURE_DIR||'/tmp/beat23'
const log=JSON.parse(await readFile(join(dir,'events.json'),'utf-8'))
const raw=join(dir,'mix.f32')
const server=await createServer({configFile:false,appType:'custom',server:{watch:null,hmr:false,host:'127.0.0.1',port:0},logLevel:'error'})
server.middlewares.use((req,res,next)=>{if(req.url!=='/mix')return next();res.setHeader('Content-Type','text/html');res.end('<link rel="icon" href="data:,">')})
await server.listen()
let browser
try {
  browser=await chromium.launch({channel:'chrome'})
  const page=await browser.newPage()
  const errors=[]
  page.on('console',m=>{if(['warning','error'].includes(m.type()))errors.push(m.text().slice(0,160))})
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(server.resolvedUrls.local[0]+'mix')
  const info=await page.evaluate(async({fps,frames,events,hero,stage})=>{
    const {Sound}=await import('/src/sound.ts')
    let now=0
    const ctx=new class extends OfflineAudioContext {get currentTime(){return now}}(2,Math.round(48000*frames/fps),48000)
    const bus=new Sound(ctx)
    await bus.prepare()
    const loaded=Object.fromEntries(Object.entries(bus.bank).map(([id,b])=>[id,[b.duration,b.numberOfChannels]]))
    bus.begin(hero,Math.floor(stage/6))
    for(const [time,method,...args] of events){
      now=time
      if(!['play','move','impact','score','boost','gate','pickup'].includes(method))throw Error(method)
      bus[method](...args)
    }
    const buffer=await ctx.startRendering()
    const l=buffer.getChannelData(0),r=buffer.getChannelData(1)
    let peak=0,energy=0,diff=0
    for(let i=0;i<l.length;i++){
      peak=Math.max(peak,Math.abs(l[i]),Math.abs(r[i]))
      energy+=l[i]**2+r[i]**2
      diff+=(l[i]-r[i])**2
    }
    window.block=(pos,n)=>{
      const both=new Float32Array(Math.min(l.length-pos,n)*2)
      for(let i=0;i<both.length/2;i++){both[2*i]=l[pos+i];both[2*i+1]=r[pos+i]}
      const bytes=new Uint8Array(both.buffer)
      let encoded=''
      for(let i=0;i<bytes.length;i+=32768)encoded+=String.fromCharCode(...bytes.subarray(i,i+32768))
      return btoa(encoded)
    }
    return {loaded,peak,rms:Math.sqrt(energy/(2*l.length)),difference:Math.sqrt(diff/l.length),length:l.length}
  },log)
  console.log(info)
  assert.deepEqual(errors,[])
  assert.equal(Object.keys(info.loaded).length,4)
  assert.ok(info.rms>.035&&info.difference>.008)
  const file=await open(raw,'w')
  try {
    const size=240000
    for(let n=0;n<info.length;n+=size){
      const block=await page.evaluate(([n,size])=>window.block(n,size),[n,size])
      await file.writeFile(Buffer.from(block,'base64'))
    }
  } finally {await file.close()}
} finally {
  await browser?.close()
  await server.close()
}
if(!process.argv.includes('--raw')){
  await mkdir('releases',{recursive:true})
  const result=spawnSync('ffmpeg',['-y','-loglevel','error','-i',join(dir,'silent.mp4'),'-f','f32le','-ar','48000','-ac','2','-i',raw,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','releases/女仆射击-2.3-油门到底-第'+(log.stage+1)+'关.mp4'],{stdio:'inherit'})
  assert.equal(result.status,0)
}
