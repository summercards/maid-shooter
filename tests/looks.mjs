// Render the standalone game at the same frame for both baselines and all palettes.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {chromium} from 'playwright-core'
import {streetLooks} from '../src/streetLooks.ts'

const out='playtest-output/looks/'
const url=pathToFileURL(out+'drive.html').href
const cases=[
  {id:'frostline',scene:'frostline',query:'?street=frostline'},
  {id:'coast',scene:'coast',query:'?street=coast'},
  ...streetLooks.map(({scene},i)=>({id:i+1,scene,query:'?look='+(i+1)}))
]
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
async function capture({id,scene,query}) {
  const page=await browser.newPage({viewport:{width:1280,height:720},offline:true})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',msg=>{if(msg.type()==='error') errors.push(msg.text().slice(0,160))})
  await page.addInitScript(()=>{
    localStorage.setItem('coastal-run:v1',JSON.stringify({sound:false}))
    let callbacks=[], time=0
    window.requestAnimationFrame=cb=>callbacks.push(cb)
    window.drawFrames=count=>{
      for(let i=0;i<count;i++){
        time=Math.max(time,performance.now())+100
        const current=callbacks
        callbacks=[]
        for(const draw of current)draw(time)
      }
    }
  })
  const draw=n=>page.evaluate(count=>window.drawFrames(count),n)
  const panel=name=>page.locator('body[data-panel="'+name+'"]').waitFor({timeout:60000})
  const click=action=>page.locator('[data-act="'+action+'"]').first().click({timeout:5000})
  await page.goto(url+query)
  await panel('home')
  assert.equal(await page.evaluate(scene=>!document.getElementById('file:/street/'+scene+'.glb'),scene),true)
  await draw(3)
  await click('start')
  await panel('story')
  for(let i=0;i<6;i++){await draw(4);await click('advance')}
  await panel('intro')
  await draw(26)
  await page.evaluate(()=>{for(let i=0;i<24&&document.body.dataset.panel==='intro';i++)window.drawFrames(1)})
  await panel('game')
  await draw(9)
  assert.equal(await page.locator('#wave').textContent(),'巡航')
  await page.evaluate(async()=>{
    await document.fonts.ready
    await Promise.all([...document.images].map(image=>image.decode()))
  })
  await page.screenshot({path:out+id+'.jpg',quality:94,animations:'disabled'})
  assert.deepEqual(errors,[])
  console.log('PASS',scene,id)
  await page.close()
}
try {
  for(const c of cases)await capture(c)
  const data=[]
  for(const {id} of cases){
    const jpeg=await readFile(out+id+'.jpg')
    data.push('data:image/jpeg;base64,'+jpeg.toString('base64'))
  }
  assert.equal(new Set(data).size,cases.length)
  const template=await readFile('tools/street/looks.html','utf8')
  const html=template.replace('/*DATA*/',()=>JSON.stringify({data,looks:streetLooks}))
  await writeFile(out+'index.html',html)
  const page=await browser.newPage({viewport:{width:1240,height:800},offline:true})
  await page.goto(pathToFileURL(out+'index.html').href)
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:out+'ten.jpg',quality:95,fullPage:true})
  await page.locator('#grid button').nth(6).click()
  assert.match(await page.locator('#play').getAttribute('href'),/drive.html\?look=7$/)
  await page.keyboard.press('ArrowRight')
  assert.match(await page.locator('#play').getAttribute('href'),/look=8$/)
  await page.keyboard.press('Escape')
  assert.equal(await page.locator('dialog').isVisible(),false)
} finally {await browser.close()}
