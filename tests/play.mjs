// pnpm build && pnpm playtest. Uses the installed Chrome and a fresh, ephemeral browser context.
import assert from 'node:assert/strict'
import { mkdir, access } from 'node:fs/promises'
import { preview } from 'vite'
import { chromium } from 'playwright-core'

await access('dist/index.html')
const portrait = process.env.PORTRAIT === "1"
const output = portrait ? "playtest-output/portrait" : "playtest-output"
await mkdir(output, { recursive:true })
const server = await preview({ configFile:false, preview:{host:'127.0.0.1', port:0, open:false}, logLevel:'error' })
let browser
try {
  browser = await chromium.launch({channel:'chrome', args:['--enable-unsafe-swiftshader']})
  const page = await browser.newPage({ viewport:portrait ? {width:390,height:844} : {width:960,height:540}, isMobile:portrait, hasTouch:portrait, deviceScaleFactor:1 })
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',msg=>{if (msg.type()==='error') errors.push(msg.text())})
  page.on('response',res=>{if(res.status()>=400) errors.push(res.status()+' '+res.url())})

  // Advance the animation clock at 10 rendered frames per game second. Game logic
  // still uses its normal fixed steps, with all inputs via actual browser events.
  await page.addInitScript(()=>{
    let callbacks = [], time = 0
    window.requestAnimationFrame = cb => callbacks.push(cb)
    window.drawFrames = count=>{
      for(let i=0;i<count;++i){
        time = Math.max(time,performance.now())+100
        const current = callbacks
        callbacks=[]
        for (const draw of current) draw(time)
      }
    }
  })
  const draw = (n=1)=>page.evaluate(count=>window.drawFrames(count),n)
  const panel = name=>page.locator('body[data-panel="'+name+'"]').waitFor({timeout:name==='home'?90000:15000})
  const button = action=>page.locator('[data-act="'+action+'"]').first()
  const click = action=>button(action).click({timeout:5000})
  const shot = async name=>{
    await page.evaluate(async()=>{
      await document.fonts.ready
      await Promise.all([...document.images].map(image=>image.decode()))
    })
    await page.screenshot({path:output+'/'+name+'.jpg',quality:91,animations:'disabled'})
  }
  await page.goto(server.resolvedUrls.local[0])
  await panel('home')
  await draw(3)
  await shot('home')
  await click('routes')
  assert.ok(await button('stage-1').isDisabled())
  await shot('routes')
  await page.locator('.perks summary').click()
  assert.equal(await page.locator('.perk-list>div').count(),8)
  await shot('perks')
  await page.locator('.perks summary').click()
  for(let j=1;j<=7;j++)await click('page-'+j)
  assert.ok(await button('stage-47').isDisabled())
  await shot('chapter8')
  await click('close')
  await click('start')
  await panel('story')
  for(let line=0;line<6;line++){
    await draw(4)
    assert.match(await page.locator('.speaker').innerText(),line%2?/琥珀/:/司机/)
    assert.doesNotMatch(await page.locator('.line').innerText(),/救|求援|营救/)
    if(line===2)await shot('story-banter')
    if(line<2)await shot(line?'story-amber-opening':'story-driver')
    if(line%2)await page.keyboard.press('Enter')
    else await click('advance')
  }
  await panel('intro')
  await draw(11)
  await shot('intro-start')
  await draw(15)
  await panel('intro')
  await shot('intro-turn')
  // Stop on the first gameplay frame so the intro cannot consume cruise time.
  await page.evaluate(()=>{
    for(let i=0;i<24 && document.body.dataset.panel==='intro';i++)window.drawFrames(1)
  })
  await panel('game')
  assert.equal(parseInt(await page.locator('#timer').textContent()),0)
  await draw(9)
  assert.equal(await page.locator('#wave').textContent(),'巡航')
  assert.equal(await page.locator('#radar .enemy, #radar .supply, #radar .gate').count(),0)
  await shot('left')
  await page.keyboard.press('ArrowRight')
  await draw(7)
  await shot('center')
  await click('right')
  await draw(9)
  await shot('right')
  const distance=()=>page.locator('#timer').textContent()
  const before=await distance()
  await page.keyboard.press('Escape')
  await panel('pause')
  await draw(12)
  await shot('pause')
  await click('resume')
  assert.equal(await distance(),before)
  await page.keyboard.press('a')
  await draw(7)
  assert.notEqual(await distance(),before)

  // Read the same lane prompts as the player, including the boss's next lane.
  let creditSeen=false, lane=0, warnings=0, boss=false, trails=0
  const waves=new Set()
  const gates=[]
  let gate, bonus=0
  async function move(delta){
    if (!delta) return
    assert.ok(Math.abs(lane+delta)<=1)
    await page.keyboard.press(delta>0?'d':'ArrowLeft')
    lane+=delta
  }
  for(let i=0;i<680;i++){
    await draw(3)
    const hud=await page.evaluate(()=>({
      screen:document.body.dataset.panel,
      wave:document.querySelector('#wave')?.textContent,
      hint:document.querySelector('#hint')?.textContent,
      danger:document.querySelector('#danger')?.textContent,
      credit:!!document.querySelector('#credit:not([hidden])'),
      overlay:!!document.querySelector('#markers .gift'),
      gifts:document.querySelectorAll('#radar .supply').length,
      enemies:document.querySelectorAll('#radar .enemy, #radar .chief').length,
      gate:Number(document.querySelector('#radar .gate')?.dataset.value),
      boosts:document.querySelector('#boosts')?.textContent??'',
    }))
    assert.ok(!hud.overlay)
    if(hud.credit && !creditSeen){
      await shot('credit')
      creditSeen=true
    }
    if(hud.screen==='result')break
    assert.equal(hud.screen,'game')
    const total=[...hud.boosts.matchAll(/(\d+)\s*%/g)].reduce((sum,m)=>sum+Number(m[1]),0)
    if(hud.wave==='火力门'||hud.wave==='攻速门'){
      assert.equal(hud.enemies+hud.gifts,0)
      assert.equal(total,bonus,'Shooting changes the gate value without granting the bonus early')
      if(!gate){
        assert.doesNotMatch(hud.hint,/救|萝丝|罗莎/)
        assert.ok(hud.gate<0)
        gate={kind:hud.wave,value:hud.gate}
        await shot('gate-'+(gates.length+1)+'-red')
      }
      assert.ok(hud.gate>=gate.value)
      if(gate.value<=0&&hud.gate>0)await shot('gate-'+(gates.length+1)+'-blue')
      gate.value=hud.gate
    }else if(gate){
      assert.match(hud.wave,/^WAVE/)
      assert.ok(gate.value>0)
      // The last 0.3 s between samples can add a few more hits before contact.
      assert.ok(total>=bonus+gate.value,'Expected the new bonus after driving through the gate: '+hud.boosts)
      bonus=total
      gates.push(gate.kind)
      gate=undefined
      await shot('gate-'+gates.length+'-reward')
      assert.equal(await page.locator('[data-act^="swap-"]').count(),0)
      assert.equal(await page.locator('.vitals b').first().textContent(),'AMBER')
    }
    if(hud.wave.startsWith('WAVE')){
      if(!waves.size){
        await draw(13)
        await shot('pack')
      }
      waves.add(hud.wave)
    }
    if(hud.wave==='暴走巨人' && !boss){
      boss=true
      await draw(14)
      await shot('boss')
    }
    if(hud.danger){
      if(!warnings++)await shot('dodge')
      assert.ok(boss)
    }
    if(hud.wave==='连续补给' && hud.hint){
      assert.equal(hud.gifts,5)
      if(!trails++)await shot('supplies')
    }
    const prompt=hud.danger||hud.hint
    if(prompt.startsWith('←'))await move(-1)
    if(prompt.endsWith('→'))await move(1)
  }
  await panel('result')
  await shot('result')
  assert.deepEqual(gates,['火力门','攻速门','火力门','攻速门','火力门','攻速门'])
  assert.ok(creditSeen && trails===6 && boss && waves.size===6 && warnings>0)
  assert.ok(await button('next').isVisible(),await page.locator('.result').innerText())
  const payout=Number((await page.locator('.results b').last().innerText()).replace(/\D/g,''))
  assert.ok(payout>=180)
  await click('crew')
  await click('hero-0')
  await shot('locked')
  assert.equal(await button('invest').count(),0)
  assert.doesNotMatch(await page.locator('.roster').innerText(),/救援|营救|救出/)
  await click('hero-1')
  await click('invest')
  await panel('home')
  await page.reload()
  await panel('home')
  await draw(4)
  assert.match(await button('crew').getAttribute('aria-label'),/琥珀/)
  assert.match(await button('crew').textContent(),/LV\.02/)
  assert.equal(await page.locator('.money b').textContent(),String(payout-70))
  await click('routes')
  assert.ok(await button('stage-1').isEnabled())
  await click('stage-1')
  await page.setViewportSize({width:390,height:844})
  const cdp=await page.context().newCDPSession(page)
  await cdp.send('Emulation.setTouchEmulationEnabled',{enabled:true})
  const touch=(type,x)=>cdp.send('Input.dispatchTouchEvent',{
    type,touchPoints:type==='touchEnd'?[]:[{x,y:430}],
  })
  await page.waitForTimeout(120)
  await draw(4)
  await shot('portrait')
  await click('start')
  await panel('story')
  await draw(4)
  await click('advance')
  await draw(4)
  assert.match(await page.locator('.speaker').innerText(),/琥珀/)
  await shot('story-cinema')
  await click('skip')
  await panel('game')
  await draw(7)
  await touch('touchStart',115)
  await touch('touchMove',195)
  await touch('touchEnd')
  await draw(7)
  await shot('portrait-game')
  await touch('touchStart',315)
  await touch('touchEnd')
  await draw(7)
  await shot('portrait-tap')
  await click('pause')
  await click('home')
  if(!portrait){
    await page.setViewportSize({width:960,height:540})
    const key='coastal-run:v1'
    const read=()=>page.evaluate(key=>JSON.parse(localStorage.getItem(key)),key)
    async function loadStage(stage,ranks,active=0){
      const save={stage,stars:Array(stage).fill(3),ranks,active,gold:1000,sound:false}
      await page.evaluate(({key,save})=>localStorage.setItem(key,JSON.stringify(save)),{key,save})
      await page.reload()
      await panel('home')
      await draw(2)
      await click('start')
      await panel('story')
      await draw(3)
    }
    // Seed only the prior stage clears, then drive by the visible HUD.
    async function drive(until){
      let seen=false
      for(let i=0;i<820;i++){
        await draw(3)
        const {panel,hint,joined,blue}=await page.evaluate(()=>({
          panel:document.body.dataset.panel,
          hint:document.querySelector('#danger')?.textContent || document.querySelector('#hint')?.textContent || '',
          joined:document.querySelector('#surge')?.textContent,
          blue:document.querySelector('.at-gate.positive')!==null,
        }))
        if(panel==='story'&&!until)return
        assert.equal(panel,'game')
        if(until && hint.includes('穿门救出') && blue && !seen){
          seen=true
          await shot('rescue-'+until)
        }
        if(until && joined?.includes('加入')){
          assert.ok(seen)
          await page.evaluate(()=>{
            for (const a of document.getElementById('surge').getAnimations({subtree:true})) {
              a.pause()
              a.currentTime=1110
            }
          })
          await page.screenshot({path:output+'/joined-'+until+'.jpg',quality:91})
          return
        }
        if(hint.startsWith('←'))await page.keyboard.press('a')
        if(hint.endsWith('→'))await page.keyboard.press('d')
      }
      assert.fail('did not reach expected campaign event')
    }
    await loadStage(30,[0,18,0],1)
    assert.match(await page.locator('.line').innerText(),/萝丝/)
    await click('skip')
    await drive('rose')
    assert.deepEqual((await read()).ranks,[16,18,0])
    assert.equal((await read()).active,1)
    // Previous versions started with Rose. The same gate must still rescue Amber.
    await loadStage(30,[18,0,0])
    await shot('radio')
    assert.match(await page.locator('.line').innerText(),/琥珀/)
    await click('skip')
    await drive('amber')
    assert.deepEqual((await read()).ranks,[18,16,0])
    await click('pause')
    await click('home')
    await click('crew')
    await click('hero-1')
    await shot('unlock')
    await click('deploy')
    await panel('home')
    await click('start')
    await click('advance')
    assert.match(await page.locator('.speaker').innerText(),/琥珀/)
    await shot('story-amber')
    assert.doesNotMatch(await page.locator('.line').innerText(),/救|困在/)
    await loadStage(36,[20,18,0],1)
    await click('skip')
    await drive('rosalia')
    assert.deepEqual((await read()).ranks,[20,18,18])
    await loadStage(47,[20,18,20],2)
    await click('skip')
    await drive()
    assert.equal((await read()).stars[47],3)
    await shot('epilogue')
    for(let j=0;j<3;j++)await click('advance')
    await shot('ending')
    await click('advance')
    await panel('result')
    assert.match(await page.locator('.result').innerText(),/全线通关/)
    await shot('clear')
  }
  assert.deepEqual(errors,[])
  console.log('PASS: story, intro, '+gates.length+' gates, '+[...waves].join(', ')+', '+trails+' trails, '+warnings+' dodges, '+payout+' coins. Training and stage 2 persisted. Screenshots in '+output)
} finally {
  await browser?.close()
  await server.close()
}
