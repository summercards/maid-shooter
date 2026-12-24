// Render a short, silent A/B comparison of the source timeline and actual
// gameplay. No game state override. Only the animation clock and keys drive it.
import { chromium } from 'playwright-core'
import { mkdir, readdir, mkdtemp, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'

const root='live2d/V110_CoastalRun'
const source=join(root,(await readdir(root)).find(name=>name.endsWith('.mp4')))
const temp=await mkdtemp(join(tmpdir(),'coast-camera-'))
await mkdir('playtest-output',{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try {
  const page=await browser.newPage({viewport:{width:960,height:540},offline:true})
  await page.addInitScript(()=>{
    let frameQueue=[],current=performance.now()
    // Keep input timestamps and animation timestamps on the same clock.
    performance.now=()=>current
    window.requestAnimationFrame=draw=>frameQueue.push(draw)
    window.frame=(step=true)=>{
      const queue=frameQueue
      frameQueue=[]
      if(step)current+=1000/24
      for(const draw of queue)draw(current)
      return document.body.dataset.panel
    }
  })
  await page.goto(pathToFileURL('dist/女仆射击.html').href)
  await page.locator('.home').waitFor()
  await page.evaluate(()=>document.fonts.ready)
  await page.keyboard.press('Enter')
  // Align the first comparison frame with gameplay, after the comic and intro.
  assert.equal(await page.evaluate(()=>document.body.dataset.panel),'story')
  await page.keyboard.press('Escape')
  for(let i=1;i<=168;i++){
    if(i===39||i===55)await page.keyboard.press('ArrowRight')
    if(i===125||i===141)await page.keyboard.press('ArrowLeft')
    let panel=await page.evaluate(i=>window.frame(i>1),i)
    assert.equal(panel,'game')
    const image=await page.screenshot({type:'jpeg',quality:94})
    await writeFile(join(temp,i+'.jpg'),image)
  }
  execFileSync('ffmpeg',['-loglevel','error','-y','-threads','2','-i',source,'-framerate','24','-i',join(temp,'%d.jpg'),
    '-filter_complex','[0:v]scale=960:540,setsar=1[a];[a][1:v]hstack=shortest=1,fps=24,format=yuv420p',
    '-an','-c:v','libx264','-threads','3','-crf','17','-movflags','+faststart','playtest-output/镜头对照.mp4'])
} finally {
  await browser.close()
  await rm(temp,{recursive:true,force:true})
}
