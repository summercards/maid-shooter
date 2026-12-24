// Check the real offline game and its live stereo graph, without sound card access.
import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
  const page=await browser.newPage({offline:true,viewport:{width:960,height:540}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||m.text().includes('Audio unavailable'))errors.push(m.text().slice(0,140))})
  await page.addInitScript(()=>{
    const loops=new Set()
    const connect=AudioNode.prototype.connect,start=AudioBufferSourceNode.prototype.start
    let meter
    const ended=[]
    AudioNode.prototype.connect=function(dest,...extra){
      if(dest instanceof AudioDestinationNode && !meter){
        meter=this.context.createAnalyser()
        meter.fftSize=4096
        connect.call(this,meter)
      }
      return connect.call(this,dest,...extra)
    }
    AudioBufferSourceNode.prototype.start=function(...args){
      if(this.loop){
        loops.add(this)
        this.addEventListener('ended',()=>{loops.delete(this);ended.push(this.buffer.duration)})
      }
      return start.apply(this,args)
    }
    window.stats=()=>{
      const a=new Float32Array(4096)
      meter?.getFloatTimeDomainData(a)
      return {tracks:[...loops].map(x=>+x.buffer.duration.toFixed(3)).sort(),ends:ended.length,
        peak:Math.max(...a.map(Math.abs)),state:meter?.context.state}
    }
  })
  await page.goto(pathToFileURL('dist/女仆射击.html').href)
  const click=async id=>page.locator('[data-act="'+id+'"]').first().click()
  const state=async label=>{
    const s=await page.evaluate(()=>window.stats())
    console.log(label,JSON.stringify(s))
    return s
  }
  const live=async()=>{
    await page.waitForFunction(()=>window.stats().tracks.length===3&&window.stats().peak>.02,null,{timeout:8000})
    const result=await state('Game')
    assert.deepEqual(result.tracks,[13.033,57.143,57.143])
    assert.equal(result.state,'running')
  }
  const quiet=async label=>{
    await page.waitForFunction(()=>window.stats().tracks.length===0&&window.stats().peak<.0001,null,{timeout:5000})
    await state(label)
  }
  await page.locator('.home').waitFor({timeout:60000})
  await click('start')
  await state('Story')
  await click('skip')
  await live()
  await click('pause')
  await quiet('Pause')
  await click('resume')
  await live()
  await click('pause')
  await click('audio')
  await click('resume')
  await page.waitForTimeout(550)
  await quiet('Muted')
  await click('pause')
  await click('audio')
  await click('resume')
  await live()
  await click('pause')
  await click('home')
  await quiet('Home')
  assert.deepEqual(errors,[])
  console.log('PASS: live offline audio, pause, resume, mute, unmute and loop cleanup')
}finally{
  await browser.close()
}
