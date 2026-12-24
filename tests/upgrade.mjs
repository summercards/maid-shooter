// Run both portable releases at one address, mirroring an in-place upgrade.
import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { readFile } from 'node:fs/promises'
const entry='https://maid-shooter.test/index.html'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
  const page=await browser.newPage({viewport:{width:960,height:540}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  const button=id=>page.locator('[data-act="'+id+'"]').first()
  let file='releases/女仆射击-2.0.html'
  await page.route(entry,async route=>route.fulfill({contentType:'text/html; charset=UTF-8',body:await readFile(file)}))
  const key='coastal-run:v1'
  const saved=()=>page.evaluate(key=>JSON.parse(localStorage.getItem(key)),key)
  await page.goto(entry)
  await page.locator('.home').waitFor({timeout:60000})
  assert.equal(await button('workshop').count(),0)
  const source={ranks:[20,18,19],stars:Array(38).fill(3),best:Array(38).fill(111),stage:38,active:2,gold:3041,sound:true}
  await page.evaluate(({key,source})=>localStorage.setItem(key,JSON.stringify(source)),{key,source})
  await page.reload()
  await button('audio').click()
  const before=await saved()
  assert.equal(before.sound,false)
  assert.equal(before.active,2)
  assert.equal(before.stage,38)
  assert.ok(!('loadout' in before))
  file='dist/女仆射击.html'
  await page.reload()
  await button('workshop').click()
  assert.equal(await button('hard').getAttribute('aria-checked'),'false')
  assert.equal(await button('quick').getAttribute('aria-pressed'),'false')
  await button('preset').click()
  const after=await saved()
  for(const field of Object.keys(source))assert.deepEqual(after[field],before[field],field)
  assert.deepEqual(after.loadout,['cryo','coil','tracker'])
  assert.equal(after.bounties.filter(Boolean).length,0)
  await page.reload()
  await button('workshop').click()
  await button('close').click()
  assert.match(await page.locator('.route').innerText(),/干船坞/)
  assert.match(await button('crew').innerText(),/罗莎莉娅/)
  assert.deepEqual(await saved(),after)
  assert.deepEqual(errors,[])
  console.log('PASS: 2.0 → 2.1 offline upgrade, stage 39, all three crew, progress, currency, preferences, parts and reload')
}finally{
  await browser.close()
}
