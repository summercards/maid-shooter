// Run once per build: node tests/amber-review.mjs before|after [dist-directory]
// Exercise the unmodified release in a fresh browser on the same clock and inputs.
import {chromium} from 'playwright-core'
import {preview} from 'vite'
import assert from 'node:assert/strict'
import {access,mkdir,writeFile,readFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {join,resolve} from 'node:path'
import {createHash} from 'node:crypto'

const pass=process.argv[2]
assert.ok(['before','after'].includes(pass),'Choose before or after')
const dist=resolve(process.argv[3]||'dist')
const root='playtest-output/amber-review', target=join(root,pass)
await access(join(dist,'index.html'))
await mkdir(target,{recursive:true})
const fps=30, width=1280, height=720, duration=14
const names=new Map([[30,'left'],[54,'left-to-center'],[73,'center'],[91,'center-to-right'],[112,'right'],[142,'return-center'],[153,'return-left'],[175,'idle'],[192,'red'],[247,'blue'],[319,'boost'],[355,'combat']])
const controls=new Map([[45,'ArrowRight'],[81,'ArrowRight'],[118,'ArrowLeft'],[144,'ArrowLeft']])
const server=await preview({configFile:false,build:{outDir:dist},preview:{host:'127.0.0.1',port:0,open:false},logLevel:'error'})
let browser,encoder
try{
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-frame-rate-limit','--disable-gpu-vsync']})
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
  await page.addInitScript(({fps})=>{
    localStorage.setItem('coastal-run:v1',JSON.stringify({sound:false}))
    let seed=3247
    Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32)
    const start=new WeakMap(),timers=new Map()
    let t=0,queue=[],serial=1000000
    performance.now=()=>t
    window.requestAnimationFrame=fn=>queue.push(fn)
    window.startClock=()=>{
      window.setTimeout=(fn,ms=0,...args)=>{timers.set(++serial,{fn,until:t+ms,args});return serial}
      window.clearTimeout=id=>timers.delete(id)
    }
    window.advance=()=>{
      t+=1000/fps
      for(const [id,{until,fn,args}] of timers)if(t>=until){timers.delete(id);fn(...args)}
      const frames=queue;queue=[]
      frames.forEach(f=>f(t))
      for(const anim of document.getAnimations()){
        if(!start.has(anim)){start.set(anim,t);anim.pause()}
        anim.currentTime=t-start.get(anim)
      }
      const $=sel=>document.querySelector(sel)
      return [document.body.dataset.panel,$('#wave')?.textContent,parseFloat($('#radar .player')?.style.left),$('#radar .gate')?.dataset.value??null,$('#boosts')?.textContent,$('#radar')?.querySelectorAll('.enemy').length]
    }
  },{fps})
  const cdp=await page.context().newCDPSession(page)
  const capture=async(name)=>{
    const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:95,optimizeForSpeed:true})
    const jpg=Buffer.from(data,'base64')
    if(name)await writeFile(join(target,name+'.jpg'),jpg)
    return jpg
  }
  const draw=()=>page.evaluate(()=>window.advance())
  const advance=n=>page.evaluate(n=>{for(let i=0;i<n;i++)window.advance()},n)
  const click=act=>page.locator('[data-act="'+act+'"]').first().click({timeout:5000})
  const ready=()=>page.evaluate(async()=>{
    await document.fonts.ready
    await Promise.all([...document.images].map(img=>img.decode()))
  })
  await page.goto(server.resolvedUrls.local[0])
  await page.locator('.home').waitFor({timeout:90000})
  await ready()
  await page.evaluate(()=>window.startClock())
  await advance(26)
  await capture('home')
  await click('start')
  await click('advance')
  await ready()
  await advance(28)
  assert.match(await page.locator('.speaker').innerText(),/琥珀/)
  await capture('story')
  await click('skip')
  assert.equal(await page.locator('.vitals b').first().textContent(),'AMBER')
  await ready()
  const output=join(target,'gameplay.mp4')
  encoder=spawn('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-f','image2pipe','-vcodec','mjpeg','-i','-','-an','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4','-crf','16','-preset','veryfast','-movflags','+faststart',output],{stdio:['pipe','ignore','inherit']})
  const exit=once(encoder,'exit')
  const log=[]
  for(let i=0;i<fps*duration;i++){
    if(controls.has(i))await page.keyboard.press(controls.get(i))
    const state=await draw()
    assert.equal(state[0],'game')
    if(i%60===0)console.log(pass,i,state.slice(1))
    log.push(state)
    const frame=await capture(names.get(i))
    if(!encoder.stdin.write(frame))await once(encoder.stdin,'drain')
  }
  encoder.stdin.end()
  assert.equal((await exit)[0],0)
  await writeFile(join(target,'timeline.json'),JSON.stringify(log))
  assert.deepEqual(errors,[])
  for(const [i,x] of [[30,20],[73,50],[112,80],[142,50],[175,20]])assert.ok(Math.abs(log[i][2]-x)<.01,'lane at frame '+i)
  assert.equal(log[175][1],'巡航')
  assert.ok(Number(log[192][3])<0&&Number(log[247][3])>0)
  assert.ok(log[319][4]?.includes('%')&&log[319][1]?.startsWith('WAVE'))
  assert.ok(log.some(r=>r[5]>0))
  if(pass==='after')assert.deepEqual(log,JSON.parse(await readFile(join(root,'before','timeline.json'),'utf8')),'The same inputs must produce the same first wave')
  const hashes={}
  for(const name of ['amber-model.glb.gz','amber-face.webp','amber-full.webp','amber-Idle_Left.fbx.gz','amber-Fire_Left.fbx.gz']){
    hashes[name]=createHash('sha256').update(await readFile(join(dist,'riders',name))).digest('hex')
  }
  await writeFile(join(target,'review.json'),JSON.stringify({width,height,fps,duration,frames:log.length,inputs:[...controls],shots:[...names],hashes,errors},null,2))
  console.log('PASS',pass,output)
}finally{
  if(encoder&&encoder.exitCode===null)encoder.kill()
  await browser?.close()
  await server.close()
}
const contactFrames=[30,73,112,192,247,355].map(i=>'eq(n,'+i+')').join('+')
execFileSync('ffmpeg',['-loglevel','error','-y','-i',join(target,'gameplay.mp4'),'-vf',
  "select='"+contactFrames+"',scale=480:270,tile=2x3",'-frames:v','1','-q:v','2',join(target,'contact.jpg')])
if(pass==='after'){
  // Ignore the upper HUD (its portrait changes, too). Pixel counts are
  // diagnostic only; inspect the actual paired frames for seams/occlusion.
  function pixels(dir,name){
    return execFileSync('ffmpeg',['-v','error','-i',join(root,dir,name+'.jpg'),'-f','rawvideo','-pix_fmt','rgb24','-'],{maxBuffer:width*height*4})
  }
  const changes={}
  for(const name of names.values()){
    const a=pixels('before',name),b=pixels('after',name)
    let total=0,x0=width,y0=height,x1=0,y1=0
    for(let y=96;y<height;y++)for(let x=0;x<width;x++){
      const i=(y*width+x)*3
      if(Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2]))<20)continue
      total++
      x0=Math.min(x0,x);y0=Math.min(y0,y)
      x1=Math.max(x1,x);y1=Math.max(y1,y)
    }
    changes[name]={count:total,bounds:total?[x0,y0,x1,y1]:null}
  }
  await writeFile(join(root,'changes.json'),JSON.stringify({ignoreTop:96,channelThreshold:20,changes},null,2))
  console.log('Visible pixel changes (below HUD)',changes)
  assert.ok(changes.left.count>0 && changes.blue.count>0,'Expected visible changes in the left idle and fire poses')
  // The upper pair is the whole game view. The lower pair uses identical
  // 2× crops for both runs, panning one half-window per steering input.
  const x=Array.from(controls,([i,key])=>(key==='ArrowRight'?'+':'-')+'320*clip((n-'+i+')/20,0,1)').join('')
  const font='/System/Library/Fonts/STHeiti Medium.ttc'
  const labels=existsSync(font)?['原版   /   局部 2×','重绘   /   局部 2×']:['BEFORE   /   2x','AFTER   /   2x']
  const layers=labels.map((label,i)=>
    '['+i+':v]split=2[full'+i+'][detail'+i+'];'+
    '[full'+i+']scale=960:540[top'+i+'];'+
    '[detail'+i+"]crop=640:360:'0"+x+"':114,scale=960:540:flags=lanczos,"+
    'drawbox=x=0:y=0:w=iw:h=44:color=0x140f23@0.94:t=fill,'+
    'drawtext='+(existsSync(font)?'fontfile='+font+':':'')+'text='+label+':fontsize=24:fontcolor='+(i?'0xffcb69':'white')+
    ':x=(w-tw)/2:y=(44-th)/2[bottom'+i+'];[top'+i+'][bottom'+i+']vstack=inputs=2[col'+i+'];')
  execFileSync('ffmpeg',['-loglevel','error','-y','-i',join(root,'before/gameplay.mp4'),'-i',join(root,'after/gameplay.mp4'),
    '-filter_complex',layers.join('')+'[col0][col1]hstack=inputs=2,drawbox=x=958:y=0:w=4:h=ih:color=0x140f23:t=fill',
    '-c:v','libx264','-threads','4','-crf','16','-preset','veryfast','-movflags','+faststart',join(root,'before-after.mp4')])
}
