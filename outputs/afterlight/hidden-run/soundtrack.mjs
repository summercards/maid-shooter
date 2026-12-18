// Run from hidden-run after test-hidden.mjs movie. No game or video writes.
import {chromium} from 'playwright'
import {build} from 'esbuild'
import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const root=new URL('./',import.meta.url)
const fps=24,rate=48000,smoke=process.argv.includes('--smoke')
const raw=smoke?null:JSON.parse(await readFile(new URL('review/telemetry.json',root),'utf8'))
const rows=smoke?Array.from({length:129*fps},(_,i)=>{
  const time=i/fps,t=time<2?0:8.6+time-2
  return [i,t,t<12.1?(t-12.1)*13.14:Math.min(1740,(t-12.1)*1740/47.95),t<60?29:0,1020,t<1?'lights':'race']
}):Array.isArray(raw)?raw:raw.frames||raw.telemetry
assert(Array.isArray(rows)&&rows.length>=8,'No frame telemetry')
for(const [i,row] of rows.entries()){
  assert(Array.isArray(row)&&row.length>=6&&row[0]===i+rows[0][0],'Invalid frame '+i)
  assert(Number.isFinite(row[1])&&Number.isFinite(row[2])&&Number.isFinite(row[3]),'Bad motion values at frame '+i)
}
const src=await readFile(new URL('src/hidden-staging.js',root),'utf8')
const start=src.indexOf('const stages='),end=src.indexOf('function outOfCar(')
assert(start>=0&&end>start,'Park path has changed')
const bundle=await build({
  stdin:{contents:`
    import {MathUtils} from 'three'
    export {score} from './src/audio.js'
    export {serviceRail} from './src/hidden-path.js'
    const {clamp,lerp}=MathUtils
    ${src.slice(start,end)}
    export const point=t=>series(stages,t)
  `,resolveDir:fileURLToPath(root),loader:'js'},
  write:false,bundle:true,format:'iife',globalName:'gameAudio'
})
const samples=rows.length*rate/fps,bytes=samples*4,pcm=Buffer.alloc(bytes)
const browser=await chromium.launch({channel:'chrome'})
try {
  const p=await browser.newPage({offline:true})
  await p.addScriptTag({content:bundle.outputFiles[0].text})
  let written=0
  await p.exposeFunction('pcmBlock',b64=>{
    const data=Buffer.from(b64,'base64')
    data.copy(pcm,written);written+=data.length
  })
  const info=await p.evaluate(async({rows,rate,samples,fps})=>{
    const ac=new OfflineAudioContext(2,samples,rate)
    window.AudioContext=function(){return ac}
    const {score,serviceRail,point}=gameAudio
    const sound=score(),path=serviceRail()
    sound.init()
    let lastStage=null
    const smooth=(v,a,b)=>{const x=Math.max(0,Math.min(1,(v-a)/(b-a)));return x*x*(3-2*x)}
    function update(i){
      const [,t,s,v,rpm,stage]=rows[i]
      if(t>0){
        sound.secret(t,s,v)
        if(t<60.05){
          const slip=(path.angle(s+4)-path.angle(s-4))*.325
          sound.motor({rpm:920+156*v,zSpeed:-v,boost:0,slip,brake:0})
        }else if(t<73){
          const [x0,z0]=point(Math.min(72.39,t)-.04),[x1,z1]=point(Math.min(72.39,t)+.04)
          const speed=Math.hypot(x1-x0,z1-z0)/.08*(1-smooth(t,72.32,72.54))
          const brake=smooth(t,70.3,71.62)
          sound.motor({zSpeed:-speed,rpm:1100+156*speed,boost:0,brake,slip:brake*(1-smooth(t,72.41,73.1))})
        }else sound.motor(null)
      }else{
        if(stage==='race'&&lastStage==='lights')sound.cue('go')
        sound.motor({zSpeed:-v,rpm:rpm||920,brake:0,boost:0,slip:0})
      }
      lastStage=stage
      sound.tick('walk',i/fps,i/fps)
    }
    update(0)
    // Browser audio controls are quantized to a render block. Give the game's
    // actual Web Audio graph one update at the start of every recorded frame.
    const passes=[]
    for(let i=1;i<rows.length;i++){
      passes.push(ac.suspend(i/fps).then(()=>{update(i);return ac.resume()}))
    }
    const mix=await ac.startRendering()
    await Promise.all(passes)
    const L=mix.getChannelData(0),R=mix.getChannelData(1)
    let peak=0,energy=0
    for(let i=0;i<samples;i++){
      peak=Math.max(peak,Math.abs(L[i]),Math.abs(R[i]))
      energy+=L[i]*L[i]+R[i]*R[i]
    }
    if(!Number.isFinite(peak)||peak<.0001)throw Error('Invalid mix level '+peak)
    const trim=Math.min(3.1,.83/peak)
    for(let at=0;at<samples;at+=131072){
      const n=Math.min(131072,samples-at),out=new Int16Array(2*n)
      for(let j=0;j<n;j++){
        const i=at+j,g=32767*trim*Math.min(1,i/(.025*rate),(samples-i)/(.23*rate))
        out[j*2]=Math.round(L[i]*g);out[j*2+1]=Math.round(R[i]*g)
      }
      const data=new Uint8Array(out.buffer)
      let str=''
      for(let j=0;j<data.length;j+=16384)str+=String.fromCharCode(...data.subarray(j,j+16384))
      await window.pcmBlock(btoa(str))
    }
    return {frames:rows.length,duration:samples/rate,peakDB:20*Math.log10(peak*trim),rmsDB:10*Math.log10(energy/(samples*2)*trim**2)}
  },{rows,rate,samples,fps})
  console.log('Offline Web Audio',info)
  assert.equal(written,bytes)
}finally{await browser.close()}
const header=Buffer.alloc(44)
header.write('RIFF');header.writeUInt32LE(bytes+36,4);header.write('WAVEfmt ',8)
header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22)
header.writeUInt32LE(rate,24);header.writeUInt32LE(rate*4,28);header.writeUInt16LE(4,32)
header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(bytes,40)
if(!smoke){
  await writeFile(new URL('review/soundtrack.wav',root),Buffer.concat([header,pcm]))
  console.log('review/soundtrack.wav',bytes+44,'bytes')
}
