import {chromium} from 'playwright'
import {mkdir} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {driverSource} from './race-driver.mjs'
const launch=channel=>chromium.launch({channel,args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling']})
const browser=await launch('chrome').catch(()=>launch())
const original=process.env.ORIGINAL==='1'
const out='.test/'+(original?'baseline':'race')+'/'+(process.env.LOW==='1'?'low':'run'),errors=[]
await mkdir(out,{recursive:true})
try{
 const page=await browser.newPage({offline:true,viewport:{width:1360,height:768}})
 page.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID')){errors.push(m.text());console.error(m.text().slice(0,500))}})
 page.on('pageerror',e=>{errors.push(e.message);console.error(e)})
 page.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))errors.push(r.url())})
 await page.addInitScript(()=>{
   const native=requestAnimationFrame.bind(window)
   window.requestAnimationFrame=fn=>window.inspectJourney?(fn.name&&fn.length===1?window.drawRace=fn:native(fn)):native(fn)
   window.runFrames=(n,dt)=>{
     window.localT??=performance.now()
     for(let i=0;i<n;i++){localT+=dt*1000;drawRace(localT)}
     return inspectJourney()
   }
 })
 await page.addInitScript({content:driverSource(process.env.LOW==='1')});
 await page.goto(new URL(original?'../Afterlight-Race.html?verify':'Afterlight-Secret-Race.html?verify',import.meta.url).href)
 await page.waitForFunction(()=>!!window.drawRace,null,{polling:200,timeout:100000})
 const step=(n=1,dt=.1)=>page.evaluate(([n,dt])=>runFrames(n,dt),[n,dt])
 const shot=async name=>{if(process.env.SCREENSHOTS!=='1')return; await page.screenshot({path:out+'/'+name+'.jpg',quality:91})}
 const kb=page.keyboard
 await page.waitForTimeout(1250)
 const st=await step(12)
 console.log(st);await shot('walk');assert.equal(st.mode,'walk')
 await kb.press('e');assert.equal((await step()).race.stage,'walk')
 const lower=process.env.LOW==='1',hz=lower?60:30
 await kb.down('w');const near=await step(2.8*hz,1/hz);await kb.up('w')
 console.log(near);await shot('board');assert(near.race.near)
 if(lower)await page.mouse.click(610,370)
 else await kb.press('e')
 const stations=[45,105,170,255,359,442,547,577,625,685,748,795,831,866,912,968,1005,1065,1152,1209,1240,1300,1380,1470,1510,1545,1570,1595,1610,1630,1655,1680,1702,1725,1747,1780,1810,1858,1914,1960,2040,2080,2110,2130,2145,2156,2164,2170,2177,2200,2350,2372,2388,2405,2460,2540,2660,2800,2960,3110,3325,3765,3800,3860,4010,4288,4360,4610,4790,4930,5140,5250,5348]
 const drive=async(n,stop=6000)=>page.evaluate(([n,stop])=>{
   let r=inspectJourney().race
   for(let i=0;i<n&&r.s<stop&&r.stage!=='eliminated';i++){
     window.testDrive(r)
     r=runFrames(1,1/30).race
   }
   return r
 },[n,stop])
 await drive(25);await shot('door')
 await drive(14);await shot('seat')
 await drive(28);await shot('wheel')
 await drive(32);await shot('grip')
 await drive(12);await shot('rise')
 await drive(3)
 const lights=await drive(90);assert.equal(lights.stage,'lights');await shot('lights')
 await kb.press('p');assert((await page.evaluate(()=>inspectJourney())).paused)
 await kb.press('p');await page.evaluate(()=>window.localT=performance.now())
 const pos=async()=>page.evaluate(()=>inspectJourney().position)
 const home=await pos()
 await page.mouse.move(456,380);await page.mouse.down()
 await page.mouse.move(806,357,{steps:9});await drive(15)
 const side=await pos()
 assert(Math.hypot(side[0]-home[0],side[2]-home[2])>4)
 await shot('orbit');await page.mouse.up()
 await drive(8);await shot('centering')
 const green=await drive(18);assert(green.go);await shot('green')
 const returned=await pos()
 assert(Math.abs(returned[0]-home[0])<.25,'chase view did not recenter')
 console.log('Manual orbit and release passed')
 let r
 for(const station of stations){
   r=await drive(520,station)
   console.log(station,r.s.toFixed(2),r.x.toFixed(2),r.stage,r.detail,r.contacts,r.rank,r.gold)
   if(r.stage==='eliminated')break
   assert(r.s>=station,'Stopped at '+r.s)
   await shot('s'+station)
 }
 const done=await drive(240)
 console.log('End',done.stage,done.s,done.detail,done.jumps,done.gold)
 assert.equal(done.stage,'eliminated')
 assert(done.jumps.includes(1702))
 assert(done.branch===(lower?'下层':'上层'))
 assert(done.s>5300)
 assert.match(done.detail,/巨猩/)
 await step(5);await shot('collapse')
 await step(21);await shot('denied')
 assert(await page.locator('#finish').isVisible())
 assert.equal(await page.locator('#onRoad').evaluate(el=>getComputedStyle(el).opacity),'1')
 assert(done.gold>0&&done.minted>=done.gold)
 assert.equal((await step()).race.stage,'eliminated')
 await kb.press('t')
 const fresh=(await step(4)).race
 assert.equal(fresh.stage,'lights')
 assert.equal(fresh.gold,0);assert.equal(fresh.drops,0)
 assert.equal(fresh.s,0);assert.equal(fresh.blockAge,0);assert.equal(fresh.hits,0)
 assert.deepEqual(fresh.jumps,[]);assert.equal(fresh.transfers,0)
 assert(fresh.ages.every(t=>t===-1));await shot('restart')
 await kb.press('x');assert.equal((await step()).race.stage,'walk');await shot('return')
 assert.deepEqual(errors,[])
 console.log('Offline drive completed.')
}finally{await browser.close()}
