import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1360,height:860},offline:true})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))errors.push(r.url())})
 await p.goto(new URL('index.html',import.meta.url).href)
 await p.waitForFunction(()=>document.querySelector('video').readyState>=1)
 const nav=p.locator('#cuts button')
 assert.equal(await nav.count(),12)
 for(const i of [0,1,2,3,4,5,6,7,8,9,10,11,8]){
   await nav.nth(i).click()
   await p.waitForFunction(()=>{const v=document.querySelector('video');return !v.seeking&&v.readyState>=2&&!v.paused})
   assert.equal(await nav.nth(i).getAttribute('aria-current'),'true')
 }
 await p.screenshot({path:'.test/review.jpg',quality:86})
 console.log('12 chapters',await p.evaluate(()=>document.querySelector('video').duration))
 await p.locator('.launch').click()
 await p.waitForURL(/Afterlight-Secret-Race.html$/)
 await p.locator('#loading').waitFor({state:'hidden',timeout:120000})
 await p.waitForTimeout(1200)
 await p.screenshot({path:'.test/actual-grid.jpg',quality:87})
 assert.equal(await p.evaluate(()=>document.querySelector('#view').getContext('webgl2').getError()),0)
 assert.deepEqual(errors,[])
 console.log('Offline launch without query parameters OK')
}finally{await browser.close()}