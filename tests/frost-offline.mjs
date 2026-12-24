// Prove the packaged game resolves its embedded city without access to Vite.
import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import {mkdir,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
const out='live2d/Scenes/Frostline/Review/offline'
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const errors=[],shotNames=[]
try{
 const page=await browser.newPage({offline:true,viewport:{width:1440,height:810}})
 page.setDefaultTimeout(60000)
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,500))})
 await page.addInitScript(()=>localStorage.setItem('coastal-run:v1',JSON.stringify({sound:false})))
 await page.goto(pathToFileURL('releases/女仆射击-2.9.html').href)
 const shot=async name=>{
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
   await page.screenshot({path:out+'/'+name+'.jpg',quality:95})
   shotNames.push(name)
 }
 await page.locator('.home').waitFor()
 assert.match(await page.locator('.route').innerText(),/灰雾大道/)
 // resource.ts removes a script only once that file has actually been decoded.
 assert.equal(await page.evaluate(()=>!document.getElementById('file:/street/frostline.glb')&&!!document.getElementById('file:/street/coast.glb')),true)
 await shot('home')
 await page.locator('.go').click()
 await page.locator('.comic').waitFor()
 await shot('driver')
 for(let i=0;i<6;i++)await page.locator('[data-act="advance"]').first().click()
 await page.locator('.hud').waitFor()
 await shot('left')
 for(const name of ['middle','right']){
    await page.keyboard.press('ArrowRight')
    await page.waitForTimeout(1100)
    await shot(name)
 }
 await page.setViewportSize({width:414,height:896})
 await shot('portrait')
 assert.deepEqual(errors,[])
 assert.equal(await page.evaluate(()=>document.querySelector('canvas').getContext('webgl2').isContextLost()),false)
 console.log('PASS offline frostline',shotNames)
}finally{
 await browser.close()
 await writeFile(out+'/review.json',JSON.stringify({errors,shotNames},null,2))
}
