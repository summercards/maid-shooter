// Technical reference overlay on an unmodified 2720 × 1530 key art.
import { chromium } from 'playwright-core'
import { readFile,writeFile } from 'node:fs/promises'
const path='live2d/Scenes/Frostline/Source/'
const image=await readFile(path+'Frostline.jpg')
const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="2720" height="1530" viewBox="0 0 1184 666">
<image href="Frostline.jpg" width="1184" height="666"/>
<g fill="none" stroke-width="1.6">
  <path d="M0 335H1184 M592 315v42" stroke="#ffbc62" stroke-dasharray="7,4"/>
  <circle cx="592" cy="335" r="6" stroke="#ffbc62"/>
  <path d="M0 511L592 335 1184 506 M0 446L592 335 1184 449 M125 666L592 335 1059 666" stroke="#70deec"/>
  <path d="M565 666L592 335 619 666 M307 394L876 394" stroke="#fde992" stroke-dasharray="6,4"/>
  <path d="M591 36V114m-12-13 12 13 12-13 M101 207L151 263 M1066 248L1014 358" stroke="#ffc271" stroke-width="2"/>
</g>
<g font-family="PingFang SC,system-ui" font-size="14" fill="#fff">
${[[21,180,171,'01   药房 · 侧悬灯箱'],[485,10,208,'02   阴天漫射光  /  冷灰'],[966,221,196,'03   检查站 · 07'],[610,297,202,'VP   消失点  50% / 50.3%'],[16,320,132,'H   地平线'],[37,526,147,'A   路缘  −9.50 m'],[1001,526,147,'B   路缘  +9.50 m'],[391,617,394,'推定    /    路宽 19 m        机高 2.62 m        26 mm'],[399,394,147,'横道   约 32 m']].map(([x,y,w,t])=>`<rect x="${x}" y="${y}" width="${w}" height="27" rx="3" fill="#091921" fill-opacity=".92"/><text x="${x+9}" y="${y+19}">${t}</text>`).join('')}
</g></svg>`
await writeFile(path+'Perspective.svg',svg)
const browser=await chromium.launch({channel:'chrome'})
try {
 const page=await browser.newPage({viewport:{width:2720,height:1530}})
 await page.setContent('<body style="margin:0">'+svg.replace('Frostline.jpg','data:image/jpeg;base64,'+image.toString('base64')))
 await page.screenshot({path:path+'Perspective.png'})
}finally{await browser.close()}
