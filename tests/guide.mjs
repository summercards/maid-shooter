import assert from 'node:assert/strict'
import { pathToFileURL } from 'node:url'
import { chromium } from 'playwright-core'
import { mkdir } from 'node:fs/promises'
await mkdir('playtest-output',{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try {
  const page=await browser.newPage({viewport:{width:1200,height:960},offline:true})
  const errors=[]
  page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
  page.on('console',e=>{if(e.type()==='error'){console.log(e.text().slice(0,200)); errors.push(e.text().slice(0,200))}})
  page.setDefaultTimeout(15000)
  await page.goto(pathToFileURL('dist/女仆射击-战役手册.html').href)
  await page.waitForSelector('#play')
  const shot=async name=>page.screenshot({path:'playtest-output/guide-'+name+'.jpg',fullPage:true,quality:92})
  const readSave=()=>page.evaluate(()=>localStorage.getItem('coastal-run:v1'))
  const before=await readSave()
  for(const width of [1200,375]){
    await page.setViewportSize({width,height:width<600?812:960})
    for(let i=0;i<48;i++){
      if(i%6===0)await page.locator('#chapters button').nth(i/6).click()
      await page.locator('#stops button').nth(i%6).click()
      assert.ok((await page.locator('#play').innerText()).includes('第 '+(i+1)+' 关'))
      const extra=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      assert.equal(extra,0,'overflow stage '+(i+1)+' on '+width)
      if(i===30)await shot(width)
    }
  }
  await page.setViewportSize({width:1200,height:760})
  for(const [n,title] of [[30,'失联电台'],[47,'冲出僵尸镇']]){
    await page.locator('#chapters button').nth(Math.floor(n/6)).click()
    await page.locator('#stops button').nth(n%6).click()
    console.log('Launch',n+1)
    await page.locator('#play').click()
    const child=page.frameLocator('#demo iframe')
    await child.locator('.home').waitFor({timeout:45000})
    console.log('Home',n+1)
    assert.match(await child.locator('.route').innerText(),new RegExp(title))
    await child.locator('[data-act="audio"]').click()
    await child.locator('.go').click()
    await child.locator('.comic').waitFor()
    if(n===30)assert.match(await child.locator('.line').innerText(),/萝丝/)
    await child.locator('[data-act="skip"]').click()
    await child.locator('.hud').waitFor()
    await child.locator('[data-act="pause"]').click()
    await page.locator('#back').click()
    assert.equal(await readSave(),before)
    console.log('Exit',n+1)
  }
  await page.goto(pathToFileURL('dist/女仆射击.html').href)
  await page.locator('.home').waitFor({timeout:45000})
  assert.match(await page.locator('.route').innerText(),/灰雾大道/)
  await page.locator('.go').click()
  await page.locator('.comic').waitFor()
  assert.doesNotMatch(await page.locator('.line').innerText(),/救/)
  assert.deepEqual(errors,[])
  console.log('PASS: 48 missions, mobile and desktop, isolated trials 31 + 48, fresh offline game')
} finally { await browser.close() }
