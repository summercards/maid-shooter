// node tests/frost-matching.mjs --glb path/to/street.glb --out /tmp/match [--white] [--smoke]
// The level concept camera has no rider, chase crop, lens shift or depth blur.
import assert from 'node:assert/strict'
import {spawn,spawnSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {once} from 'node:events'
import {mkdir,mkdtemp,readFile,rm,writeFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join,relative,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {parseArgs} from 'node:util'
import {chromium} from 'playwright-core'
import {createServer} from 'vite'

const root=fileURLToPath(new URL('../',import.meta.url))
const {values:args}=parseArgs({options:{
  glb:{type:'string'},out:{type:'string',default:'playtest-output/frost-matching'},
  white:{type:'boolean'},smoke:{type:'boolean'},'environment-only':{type:'boolean',default:true},
}})
assert.ok(args.glb,'Specify a full street model with --glb')
const glb=resolve(args.glb), out=resolve(args.out)
const source=join(root,'live2d/Scenes/Frostline/Source/Frostline.jpg')
const [model,reference]=await Promise.all([readFile(glb),readFile(source)])
const sha256=data=>createHash('sha256').update(data).digest('hex')
const fps=24, hold=fps, frames=5*fps
const indices=args.smoke?[0,24,71,119]:Array.from({length:frames},(_,i)=>i)
const settings={width:1920,height:1080,fps,hold,filmWidth:36,focalLength:26,eyeHeight:2.62,white:!!args.white}

// Import the game's actual street and the same instance of Three.js in Vite.
const entry=join(root,'frost-matching-entry.js')
const modulePlugin={
  name:'frost-matching',
  resolveId(id){if(id==='/frost-matching-entry.js')return entry},
  load(id){
    if(id===entry)return `export * as T from 'three'
      export {createStreet} from '/src/street.ts'
      export {stages} from '/src/game.ts'`
  },
}

async function prepare({width,height,fps,filmWidth,focalLength,eyeHeight,white}){
  const {T,createStreet,stages}=await import('/frost-matching-entry.js')
  const art=new Image()
  art.src='/reference.jpg'
  await Promise.all([art.decode(),document.fonts.load('italic 800 68px "Barlow Condensed"')])
  const {naturalWidth:w,naturalHeight:h}=art
  if(w*height!==h*width)throw Error('The concept and the matched camera must both be 16:9')
  const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})
  renderer.setSize(w,h,false)
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  const scene=new T.Scene()
  const street=await createStreet(scene)
  street.setChapter(stages[0].chapter)
  street.truck.visible=false
  const hidden=[street.truck.name]
  scene.traverse(node=>{
    if(!node.isMesh||!node.parent.name.startsWith('Strip'))return
    // Reused wreck shadows are on the road. New sidewalk shadows use the same
    // Contact material and node name but sit on the raised 0.13 m pavement.
    const oldContact=node.material.name==='Contact'&&node.geometry.boundingBox.max.y<.03
    // The three original wreck windshields were exported as separate meshes.
    if(node.material.name==='Retired'||node.material.name==='SalvageTrim'||oldContact||/^Strip\d+_Glass$/.test(node.name)){
      node.visible=false
      hidden.push(node.name)
    }
  })
  const camera=new T.PerspectiveCamera(40,w/h,.1,600)
  camera.position.set(0,eyeHeight,0)
  camera.filmGauge=filmWidth
  camera.setFocalLength(focalLength)
  camera.updateMatrixWorld()
  const speed=stages[0].speed
  const panel=document.createElement('canvas')
  panel.width=width
  panel.height=height
  const ctx=panel.getContext('2d',{alpha:false})
  ctx.imageSmoothingQuality='high'
  ctx.textBaseline='middle'
  const whiteInk='#ebf2f4',muted='#9eb2ba',amber='#ffc07b',line='#354551'
  function text(value,x,y,size,color=whiteInk,align='left',face=''){
    ctx.fillStyle=color
    ctx.textAlign=align
    ctx.font=face||('500 '+size+'px "PingFang SC",sans-serif')
    ctx.fillText(value,x,y)
  }
  function rect(x,y,width,height,color){
    ctx.fillStyle=color
    ctx.fillRect(x,y,width,height)
  }
  rect(0,0,width,height,'#101a22')
  text('FROSTLINE',56,91,68,whiteInk,'left','italic 800 68px "Barlow Condensed"')
  text('概念机位对照',1864,91,32,whiteInk,'right')
  rect(56,157,1808,2,line)
  rect(56,157,90,3,amber)
  text('概念原图',56,217,34)
  text(w+' × '+h,904,217,24,muted,'right')
  text(white?'道路白模':'场景实拍',1016,217,34)
  ctx.drawImage(art,0,270,960,540)
  text('机高',56,901,24,muted)
  text(eyeHeight.toFixed(2)+' m',130,901,30)
  text('焦距',330,901,24,muted)
  text(focalLength+' mm',404,901,30)
  text('片门宽',594,901,24,muted)
  text(filmWidth+' mm',692,901,30)
  text('俯仰',56,987,24,muted)
  text('0°',130,987,30)
  text('朝向',330,987,24,muted)
  text('沿道路中线水平向前',404,987,27)
  text('前进距离',1016,901,24,muted)
  rect(960,868,2,148,line)
  window.frameAt=step=>{
    // The runtime scrolls the street past a stationary camera, in metres.
    const distance=step*speed/fps
    street.update(distance)
    renderer.render(scene,camera)
    if(renderer.getContext().isContextLost())throw Error('WebGL context lost')
    ctx.drawImage(renderer.domElement,960,270,960,540)
    rect(1320,177,550,80,'#101a22')
    text(step?'原速前进    '+speed.toFixed(2)+' m/s':'起点定帧',1864,217,25,amber,'right')
    rect(1440,860,440,88,'#101a22')
    text(distance.toFixed(2)+' m',1864,901,36,amber,'right','500 36px Menlo,monospace')
    rect(1010,974,860,26,'#101a22')
    rect(1016,985,848,4,line)
    const end=1016+848*step/(4*fps)
    rect(1016,985,end-1016,4,amber)
    rect(end-2,976,4,22,amber)
    return {
      panel:panel.toDataURL('image/jpeg',.97).split(',')[1],
      still:step===0?renderer.domElement.toDataURL('image/png').split(',')[1]:undefined,
    }
  }
  return {
    sourceSize:[w,h],speed,hidden,eye:camera.position.toArray(),direction:camera.getWorldDirection(new T.Vector3()).toArray(),
    projection:camera.projectionMatrix.toArray(),verticalFov:camera.fov,focalPixels:camera.projectionMatrix.elements[0]*w/2,
  }
}

function verify(video){
  const result=spawnSync('ffmpeg',['-hide_banner','-nostats','-xerror','-progress','pipe:1','-i',video,'-map','0:v:0',
    '-fps_mode','passthrough','-f','null','-'],{encoding:'utf8'})
  assert.equal(result.status,0,result.stderr)
  assert.match(result.stderr,/Video: h264[^\n]+1920x1080[^\n]+24 fps/)
  assert.doesNotMatch(result.stderr,/Audio:/)
  const decoded=Number([...result.stdout.matchAll(/^frame=(\d+)/gm)].at(-1)?.[1])
  assert.equal(decoded,indices.length)
  return {decoded,seconds:decoded/fps,audio:false}
}

await mkdir(out,{recursive:true})
const cacheDir=await mkdtemp(join(tmpdir(),'frost-match-vite-'))
let server,browser,encoder
try{
  server=await createServer({root,cacheDir,configFile:false,plugins:[modulePlugin],logLevel:'error',
    optimizeDeps:{entries:['src/street.ts','src/game.ts']},server:{host:'127.0.0.1',port:0,hmr:false,watch:null}})
  await server.listen()
  const url=server.resolvedUrls.local[0]
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader','--disable-frame-rate-limit','--disable-gpu-vsync']})
  const page=await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1})
  const errors=[],requests=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,500))})
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  await page.route(url+'match.html',r=>r.fulfill({contentType:'text/html',body:
    '<!doctype html><link rel="icon" href="data:,"><link rel="stylesheet" href="/node_modules/@fontsource/barlow-condensed/latin-800-italic.css">'}))
  await page.route(url+'reference.jpg',r=>r.fulfill({contentType:'image/jpeg',body:reference}))
  await page.route(/\/street\/(coast|frostline)\.glb(?:\?.*)?$/,r=>{
    requests.push(new URL(r.request().url()).pathname)
    return r.fulfill({contentType:'model/gltf-binary',body:model})
  })
  await page.goto(url+'match.html')
  const camera=await page.evaluate(prepare,settings)
  assert.equal(requests.length,1)
  assert.ok(Math.abs(camera.focalPixels-settings.focalLength*camera.sourceSize[0]/settings.filmWidth)<1e-6)
  assert.ok(camera.direction[2]===-1&&camera.projection[8]===0&&camera.projection[9]===0)
  const video=join(out,'matching.mp4')
  encoder=spawn('ffmpeg',['-loglevel','error','-y','-framerate',String(fps),'-f','image2pipe','-vcodec','mjpeg','-i','-',
    '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-an',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4',
    '-crf','16','-preset','veryfast','-movflags','+faststart',video],{stdio:['pipe','ignore','inherit']})
  const exit=once(encoder,'exit')
  let image
  for(const i of indices){
    const step=Math.max(0,i-hold+1)
    if(i===0||step){
      const {panel,still}=await page.evaluate(step=>window.frameAt(step),step)
      assert.deepEqual(errors,[])
      image=Buffer.from(panel,'base64')
      if(i===0){
        const png=Buffer.from(still,'base64')
        assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],camera.sourceSize)
        await writeFile(join(out,'camera.png'),png)
        await writeFile(join(out,'matching.jpg'),image)
      }
    }
    if(!encoder.stdin.write(image))await once(encoder.stdin,'drain')
  }
  encoder.stdin.end()
  assert.equal((await exit)[0],0)
  const report={
    ...settings,smoke:!!args.smoke,environmentOnly:true,camera,video:verify(video),
    input:relative(root,glb),inputSha256:sha256(model),request:requests[0],
    reference:relative(root,source),referenceSha256:sha256(reference),endDistance:camera.speed*((frames-hold)/fps),errors,
  }
  await writeFile(join(out,'matching.json'),JSON.stringify(report,null,2)+'\n')
  console.log('PASS',out,indices.length+' frames')
}finally{
  if(encoder&&encoder.exitCode===null)encoder.kill()
  await browser?.close()
  await server?.close()
  await rm(cacheDir,{recursive:true,force:true})
}
