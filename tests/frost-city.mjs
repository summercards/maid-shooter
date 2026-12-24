// node tests/frost-city.mjs --glb public/street/frostline.glb --out /tmp/frost
// Use --loop for a complete 246 m pass and the next 7 m.
// Add --before another.glb to compare two captures, --environment-only for an
// empty street, --start <metres> to offset the road, or --smoke for a five-frame
// check. No build or asset swap needed. Frame indices are zero-based.
import assert from 'node:assert/strict'
import {spawn, execFileSync, spawnSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {once} from 'node:events'
import {existsSync} from 'node:fs'
import {mkdir, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join, resolve, relative} from 'node:path'
import {fileURLToPath} from 'node:url'
import {parseArgs} from 'node:util'
import {chromium} from 'playwright-core'
import {createServer} from 'vite'

const {values:options}=parseArgs({options:{
  glb:{type:'string'}, before:{type:'string'}, out:{type:'string',default:'playtest-output/frost-city'},
  'environment-only':{type:'boolean'}, loop:{type:'boolean'}, smoke:{type:'boolean'}, start:{type:'string',default:'0'},
}})
const root=fileURLToPath(new URL('../',import.meta.url))
const out=resolve(options.out), start=Number(options.start)
assert.ok(Number.isFinite(start)&&start>=0,'--start is the initial road offset in metres')
const width=1920, height=1080, fps=24, duration=options.loop?40:12, frames=duration*fps
const environmentOnly=!!options['environment-only']
const controls=[[24,-1],[72,1],[108,1],[156,-1]]
if(options.loop)controls.push([304,-1],[656,1])
const shots=new Map([[0,'center'],[56,'left'],[140,'right'],[228,'close'],[frames-1,'return']])
if(options.loop){
  // Capture both sides of the visible loop seam in addition to the full MP4.
  for(const i of [929,930,931])shots.set(i,'seam-'+i)
}
const indices=options.smoke?[...shots.keys()]:Array.from({length:frames},(_,i)=>i)
const codec=['-an','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
  '-c:v','libx264','-threads','4','-crf','16','-preset','veryfast','-movflags','+faststart']
const save=(dir,name,value)=>writeFile(join(dir,name),JSON.stringify(value,null,2)+'\n')

// Keep source edits in Vite's in-memory transform. Run the game's real street,
// suspension, actor, gate and focus updates before reading the WebGL canvas.
const reviewHook={
  name:'frost-review',enforce:'pre',
  transform(code,id){
    if(!id.endsWith('/src/world.ts'))return
    const render='focus(scene,cam,muzzle)'
    assert.ok(code.includes(render),'Check the render hook in src/world.ts')
    return code.replace(render,'if(window.reviewFrame(scene,cam,truck)) '+render)
  },
}

async function setup({fps,controls,environmentOnly,start}){
  const [{createWorld},{Run,spacing}]=await Promise.all([import('/src/world.ts'),import('/src/game.ts')])
  await document.fonts.load('italic 800 208px "Barlow Condensed"')
  const random=seed=>()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32)
  Math.random=random(3247)
  const canvas=document.querySelector('canvas')
  const run=new Run(0,1,1,random(1248))
  const world=await createWorld(canvas,run.hero.id)
  world.setChapter(run.course.chapter)
  // Start from the first turn's middle pose (chase.json, frame 54). Only the
  // steering rail is primed. Distances and encounter timers begin at t = 0.
  run.rail.step(-1,0,1/60)
  run.travel=run.destination=run.lane=run.x=0
  run.distance=start
  const steering=new Map(controls)
  let index=-1, tick=0, capture=false, state, street, strips, previous
  const recycles=[]
  const ease=(a,b)=>{
    const t=Math.max(0,Math.min(1,(index-a)/(b-a)))
    return t*t*(3-2*t)
  }
  window.reviewFrame=(scene,cam,truck)=>{
    if(!street){
      street=scene.children.find(node=>node.getObjectByName('Strip0'))
      strips=[0,1,2,3].map(i=>street.getObjectByName('Strip'+i))
    }
    const offsets=strips.map(s=>s.position.z)
    if(previous)offsets.forEach((z,i)=>{
      if(z<previous[i])recycles.push({index,strip:strips[i].name,distance:run.distance,from:previous[i],to:z})
    })
    previous=offsets
    if(!capture)return false
    if(environmentOnly){
      for(const node of scene.children){
        if(node!==street&&!node.isLight&&!node.material?.isShadowMaterial)node.visible=false
      }
    }
    // This final 0.55 m dolly is a review-only move along the optical axis.
    const push=.55*(ease(184,220)-ease(236,272))
    cam.translateZ(-push)
    cam.updateMatrixWorld()
    const m=cam.projectionMatrix.elements
    state={
      index, time:run.time, distance:run.distance, lane:run.lane, x:run.x, rail:run.rail.frame,
      camera:cam.position.toArray(), rotation:cam.quaternion.toArray(), projection:[m[0],m[5],m[8],m[9]],
      focalPx:m[5]*canvas.height/2, focalMm36:m[0]*18, push, truck:truck.position.toArray(), strips:offsets,
    }
    return true
  }
  window.capture=target=>{
    while(index<target){
      index++
      if(steering.has(index))run.move(steering.get(index))
      // Match src/main.ts's 60 Hz physics, including the 2/3-tick cadence at 24 fps.
      while(tick<Math.floor(index*60/fps)){run.step(1/60);tick++}
      capture=index===target
      world.frame(index?1/fps:0,run)
      run.events.length=0
    }
    if(canvas.getContext('webgl2').isContextLost())throw Error('WebGL context lost')
    return {state,recycles:recycles.splice(0),jpeg:canvas.toDataURL('image/jpeg',.96).split(',')[1]}
  }
  return {width:canvas.width,height:canvas.height,spacing,speed:run.course.speed,hero:run.hero.id}
}

// Decode to the end. The project's local ffmpeg distribution omits ffprobe.
function verify(file){
  const result=spawnSync('ffmpeg',['-hide_banner','-nostats','-xerror','-progress','pipe:1','-i',file,
    '-map','0:v:0','-fps_mode','passthrough','-f','null','-'],{encoding:'utf8'})
  assert.equal(result.status,0,result.stderr)
  assert.match(result.stderr,/Video: h264[^\n]+1920x1080[^\n]+24 fps/)
  assert.doesNotMatch(result.stderr,/Audio:/)
  const count=Number([...result.stdout.matchAll(/^frame=(\d+)/gm)].at(-1)?.[1])
  assert.equal(count,indices.length,'Decoded frame count')
  return {file:relative(out,file),decoded:count,seconds:count/fps,audio:false}
}

async function record(browser,url,dir,glb){
  await mkdir(dir,{recursive:true})
  const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,reducedMotion:'no-preference'})
  const errors=[], requests=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',message=>{if(message.type()==='error')errors.push(message.text().slice(0,400))})
  page.on('response',response=>{if(response.status()>=400)errors.push(response.status()+' '+response.url())})
  const replacement=glb?await readFile(resolve(glb)):null
  await page.route(/\/street\/(coast|frostline)\.glb(?:\?.*)?$/,route=>{
    requests.push(new URL(route.request().url()).pathname)
    return replacement?route.fulfill({body:replacement,contentType:'model/gltf-binary'}):route.continue()
  })
  await page.route(url+'review.html',route=>route.fulfill({contentType:'text/html',body:
    '<!doctype html><link rel="icon" href="data:,"><link rel="stylesheet" href="/node_modules/@fontsource/barlow-condensed/latin-800-italic.css">'+
    '<style>body{margin:0}canvas{display:block;width:100vw;height:100vh}</style><canvas></canvas>'}))
  let encoder
  try{
    await page.goto(url+'review.html')
    const info=await page.evaluate(setup,{fps,controls,environmentOnly,start})
    assert.equal(info.width,width)
    assert.equal(info.height,height)
    assert.equal(requests.length,1,'Expected a single street model')
    const input=glb?resolve(glb):join(root,'public',requests[0])
    const hash=createHash('sha256').update(replacement??await readFile(input)).digest('hex')
    const video=join(dir,'drive.mp4')
    encoder=spawn('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-f','image2pipe','-vcodec','mjpeg','-i','-',
      '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',...codec,video],
      {stdio:['pipe','ignore','inherit']})
    const exit=once(encoder,'exit')
    const timeline=[],keyframes={},recycles=[]
    for(const index of indices){
      const {state,jpeg,recycles:crossed}=await page.evaluate(i=>window.capture(i),index)
      assert.deepEqual(errors,[])
      assert.equal(state.index,index)
      assert.ok(Math.abs(state.time-Math.floor(index*60/fps)/60)<1e-6,'Simulation time')
      assert.ok(Math.abs(state.distance-start-state.time*info.speed)<1e-6,'Road speed')
      recycles.push(...crossed)
      const data=Buffer.from(jpeg,'base64')
      if(shots.has(index)){
        const name=shots.get(index)
        const lane=name==='left'?-1:name==='right'?1:0
        assert.equal(state.lane,lane)
        assert.ok(Math.abs(state.x-lane*info.spacing)<1e-6,'Lane alignment at '+index)
        keyframes[name]=state
        await writeFile(join(dir,name+'.jpg'),data)
      }
      if(!encoder.stdin.write(data))await once(encoder.stdin,'drain')
      timeline.push(state)
      if(index%48===0)console.log(relative(root,input),index,state.distance.toFixed(2)+' m')
    }
    encoder.stdin.end()
    assert.equal((await exit)[0],0)
    assert.equal(keyframes.center.rail,54)
    assert.equal(keyframes.close.push,.55)
    assert.equal(keyframes.return.push,0)
    if(options.loop){
      assert.ok(keyframes.return.distance-start>246)
      assert.equal(new Set(recycles.map(x=>x.strip)).size,4)
    }
    const report={model:relative(root,input),request:requests[0],sha256:hash,...info,fps,start,environmentOnly,
      smoke:!!options.smoke,video:verify(video),controls,keyframes,recycles,errors}
    await save(dir,'review.json',report)
    await writeFile(join(dir,'timeline.json'),JSON.stringify(timeline)+'\n')
    return timeline
  }finally{
    if(encoder&&encoder.exitCode===null)encoder.kill()
    await page.close()
  }
}

function compare(){
  // Top row: full frames. Bottom row: synchronized 1:1 details of the two
  // shoulders, following the turn from the left lane to the right lane.
  const font='/System/Library/Fonts/STHeiti Medium.ttc'
  const labels=existsSync(font)?['对照','当前']:['BEFORE','AFTER']
  const cropX=options.smoke?'960*gte(n,2)':'960*clip((t-3)/2,0,1)'
  const layers=labels.map((label,i)=>
    '['+i+':v]split[main'+i+'][crop'+i+'];[main'+i+']scale=960:540[full'+i+'];'+
    '[crop'+i+"]crop=960:540:'"+cropX+"':0,"+
    'drawbox=x=0:y=ih-42:w=iw:h=42:color=0x10171b@.85:t=fill,'+
    'drawtext='+(existsSync(font)?'fontfile='+font+':':'')+'text='+label+'  /  2x:fontsize=22:fontcolor=white:x=20:y=h-33[detail'+i+'];'+
    '[full'+i+'][detail'+i+']vstack[col'+i+'];').join('')
  const file=join(out,'comparison.mp4')
  execFileSync('ffmpeg',['-loglevel','error','-y','-i',join(out,'before/drive.mp4'),'-i',join(out,'drive.mp4'),
    '-filter_complex',layers+'[col0][col1]hstack,drawbox=x=958:y=0:w=4:h=ih:color=0x10171b:t=fill',...codec,file])
  return verify(file)
}

const cacheDir=await mkdtemp(join(tmpdir(),'frost-vite-'))
let server,browser
try{
  server=await createServer({root,cacheDir,configFile:false,logLevel:'error',plugins:[reviewHook],
    optimizeDeps:{entries:['src/world.ts']},server:{host:'127.0.0.1',port:0,hmr:false,watch:null}})
  await server.listen()
  const url=server.resolvedUrls.local[0]
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-frame-rate-limit','--disable-gpu-vsync']})
  const timeline=await record(browser,url,out,options.glb)
  if(options.before){
    const before=await record(browser,url,join(out,'before'),options.before)
    assert.deepEqual(before,timeline,'Both models must produce identical camera and road transforms')
    await save(out,'comparison.json',{left:options.before,right:options.glb??'default',samePath:true,video:compare()})
  }
  console.log('PASS',out,indices.length+' frames')
}finally{
  await browser?.close()
  await server?.close()
  await rm(cacheDir,{recursive:true,force:true})
}
