import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { preview } from 'vite'
import { mkdir } from 'node:fs/promises'

const output='playtest-output/workshop'
await mkdir(output,{recursive:true})
const server=await preview({configFile:false,preview:{host:'127.0.0.1',port:0,open:false},logLevel:'error'})
let browser
try{
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
  const page=await browser.newPage({viewport:{width:960,height:540}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  page.setDefaultTimeout(16000)
  await page.addInitScript(()=>{
    let queue=[],t=0
    window.requestAnimationFrame=f=>queue.push(f)
    window.draw=n=>{
      for(let i=0;i<n;i++){
        t=Math.max(t,performance.now())+100
        const draw=queue;queue=[]
        for(const f of draw)f(t)
      }
    }
  })
  const draw=n=>page.evaluate(n=>window.draw(n),n)
  const button=name=>page.locator('[data-act="'+name+'"]').first()
  const click=name=>button(name).click()
  const panel=name=>page.locator('body[data-panel="'+name+'"]').waitFor({timeout:60000})
  const snap=async name=>{
    await page.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(img=>img.decode()))})
    await page.screenshot({path:output+'/'+name+'.jpg',animations:'disabled',quality:92})
  }
  const read=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('coastal-run:v1')))
  const resize=async(width,height)=>{await page.setViewportSize({width,height});await draw(2)}
  await page.goto(server.resolvedUrls.local[0])
  await panel('home')
  await draw(2)
  await snap('fresh')
  await click('workshop')
  await panel('workshop')
  assert.ok(await button('part-1').isDisabled())
  await click('part-0')
  await click('socket-1')
  await click('part-5')
  assert.deepEqual((await read()).loadout,['split','bumper',''])
  await click('part-5')
  await click('preset')
  await click('hard')
  await click('quick')
  await snap('fresh-workshop')
  await click('close')
  await snap('hard-home')
  const newProfile={stage:1,stars:[3],ranks:[4,0,0],sound:false}
  await page.evaluate(data=>localStorage.setItem('coastal-run:v1',JSON.stringify(data)),{...await read(),...newProfile})
  await page.reload()
  await panel('home')
  await click('start')
  await panel('game')
  await draw(14)
  await snap('commission')
  await draw(273)
  // The second stage's second primary gate is in the left lane, blast in centre.
  await page.evaluate(()=>{for(let i=0;i<55 && !document.querySelector('.fork');i++)window.draw(1)})
  assert.equal(await page.locator('#radar .gate').count(),2)
  await snap('fork')
  await click('right')
  await draw(28)
  await snap('blast')
  await draw(15)
  assert.match(await page.locator('#tactics').innerText(),/爆破1/)
  await draw(12)
  await snap('blast-wave')
  await click('pause')
  await snap('pause')
  await click('home')
  const seed={stage:47,stars:Array(47).fill(3),ranks:[20,17,18],sound:false}
  await page.evaluate(data=>localStorage.setItem('coastal-run:v1',JSON.stringify(data)),{...await read(),...seed})
  await page.reload()
  await panel('home')
  await click('workshop')
  await click('socket-2')
  await click('preset')
  await snap('late')
  for(const [w,h] of [[844,390],[375,812],[320,568]]){
    await resize(w,h)
    await snap('late-'+w)
    assert.ok(await page.locator('.workshop').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
  }
  await resize(960,540)
  await click('close')
  await click('start')
  await panel('game')
  await draw(2)
  await snap('late-combat')
  if(process.env.FULL){
    const flags=await page.evaluate(()=>{
      let cooldown=0, lane=-1
      let forks=0,prev=false
      const mods=[]
      for(let i=0;i<2350 && document.body.dataset.panel==='game';i++){
        window.draw(1)
        const fork=document.querySelector('.fork')
        if(fork&&!prev){forks++;mods.push(fork.dataset.mod)}
        prev=!!fork
        const hint=document.querySelector('#danger')?.textContent||document.querySelector('#hint')?.textContent||''
        const dir=fork ? Math.sign((parseFloat(fork.style.left)-50)/30-lane) : hint.startsWith('←')?-1:hint.endsWith('→')?1:0
        if(dir && ++cooldown>=4){
          document.querySelector(dir>0?'.rhs':'.lhs').click()
          lane+=dir;cooldown=0
        }else if(!dir)cooldown=0
      }
      return {forks,mods}
    })
    assert.equal(flags.forks,3)
    await panel('result')
    await snap('late-result')
    assert.ok((await read()).bounties[47])
  }
  assert.deepEqual(errors,[])
  console.log('PASS: workshop, save persistence, direct driving, paired gates, combat, commission, mobile sizing')
} finally {
  await browser?.close()
  await server.close()
}
