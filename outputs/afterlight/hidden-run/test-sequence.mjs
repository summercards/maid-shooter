import assert from 'node:assert/strict'
import {build} from 'esbuild'
import {chromium} from 'playwright'
import {writeFile} from 'node:fs/promises'
import {backwardDrive} from './src/hidden-path.js'

const timings=[]
for(const fps of [24,30,60,120]){
 const rail=backwardDrive()
 rail.begin({s:-10,x:1.75,zSpeed:-10,wheels:{x:0},heading:0})
 let n=0,foldAt,exitAt
 while(rail.stage!=='visor'&&n<fps*145){
   const previous=rail.s
   rail.step(1/fps,1,0);n++
   assert(rail.s>=previous)
   if(rail.fold===1)foldAt??=rail.s
   if(rail.stage==='park')exitAt??=n/fps
   assert.equal(rail.passed,rail.film>=64.2)
   assert.equal(rail.key,rail.film>=106.4)
   assert.equal(rail.score,rail.film>=126.45?5432:0)
 }
 assert.equal(rail.stage,'visor')
 assert(foldAt<-10)
 assert.deepEqual(rail.path.at(rail.path.length).toArray(),[0,0,95])
 timings.push({fps,foldAt,exitAt})
}
assert(Math.max(...timings.map(v=>v.exitAt))-Math.min(...timings.map(v=>v.exitAt))<.05)
const {outputFiles}=await build({stdin:{contents:`
  import * as T from 'three'
  import {makeVehicle} from './src/race-vehicles.js'
  import {makeEnding} from './src/hidden-staging.js'
  export function test(){
   const park=new T.Group(),car=makeVehicle('hero'),end=makeEnding(park)
   car.userData.contact=car.getObjectByName('Tire contact patches')
   const hand=park.getObjectByName('Receiving hand'),key=park.getObjectByName('The copper key')
   const measures={maxHeldOffset:0,maxKeyStep:0,apex:0,minExitY:Infinity,approach:[],grip:[]}
   let last=null
   for(let i=0;i<=270;i++){
     const t=60.05+i/120
     end.animate(t,car)
     measures.apex=Math.max(measures.apex,car.position.y)
     measures.minExitY=Math.min(measures.minExitY,car.position.y)
     if(i%54===0)measures.approach.push(car.position.toArray())
   }
   end.animate(64.2,car);measures.finishZ=car.position.z
   for(let i=0;i<=980;i++){
     const t=105+i/120
     end.animate(t,car)
     const palm=hand.getWorldPosition(new T.Vector3()),p=key.getWorldPosition(new T.Vector3())
     if(last)measures.maxKeyStep=Math.max(measures.maxKeyStep,p.distanceTo(last))
     last=p
     if(t>=106.43)measures.maxHeldOffset=Math.max(measures.maxHeldOffset,p.distanceTo(palm))
     if(i%60===0)measures.grip.push({t,mm:1000*p.distanceTo(palm),visible:key.visible})
   }
   return measures
  }`,resolveDir:process.cwd()},bundle:true,format:'iife',globalName:'sequence',write:false})
const browser=await chromium.launch({channel:'chrome'})
try{
 const p=await browser.newPage({offline:true})
 await p.addScriptTag({content:outputFiles[0].text})
 const result=await p.evaluate(()=>sequence.test())
 console.log(timings,result)
 assert.equal(result.finishZ,54)
 assert(result.minExitY>=0&&result.apex>2.5)
 assert(result.maxKeyStep<.03&&result.maxHeldOffset<.034)
 assert(result.grip.every(q=>q.visible))
 await writeFile('review/sequence.json',JSON.stringify({timings,result},null,2))
}finally{await browser.close()}
