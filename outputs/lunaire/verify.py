import subprocess,json,os
from pathlib import Path
ROOT=Path(__file__).parent
CLI=r'C:\Users\zhuangmenghong\.workbuddy\binaries\node\workspace\node_modules\agent-browser\bin\agent-browser-win32-x64.exe'
ENV=os.environ.copy()
ENV['PATH']=r'C:\Users\zhuangmenghong\.workbuddy\binaries\node\versions\22.22.2-3;C:\Windows\System32;C:\Windows'
results=[]
def run(*args):
 r=subprocess.run([CLI,*args],capture_output=True,text=True,encoding='utf-8',errors='replace',env=ENV,timeout=35)
 text=r.stdout.strip()
 print('COMMAND',args[0],text,r.stderr,flush=True)
 if r.returncode:raise RuntimeError(str(args)+r.stderr)
 return text
def ev(js):return run('eval',js)
try:
 run('set','viewport','1440','1000')
 run('open',(ROOT/'index.html').as_uri()+'?test=1')
 run('snapshot','-i')
 ev('window.__errors=[];window.addEventListener("error",e=>__errors.push(e.message));JSON.stringify({width:innerWidth,height:innerHeight,state:__gameTest.state})')
 run('screenshot',str(ROOT/'title-check.png'))
 run('click','#startBtn')
 results.append(ev('JSON.stringify(__gameTest.state)'))
 results.append(ev('(()=>{let g=__gameTest;g.player.inv=999;g.setPointer(800,420,true);for(let i=0;i<150;i++)g.step(.016);g.setPointer(800,420,false);if(g.state.ammo>=90)throw Error("shoot failed");return JSON.stringify(g.state)})()'))
 results.append(ev('(()=>{let g=__gameTest;g.reload();if(g.player.reload<=0)throw Error("reload failed");for(let i=0;i<110;i++)g.step(.016);if(g.state.ammo!==90)throw Error("reload not complete");g.dash();if(g.player.dashCd<=0)throw Error("dash failed");g.nova();if(g.player.novaCd<=0)throw Error("nova failed");return "shoot reload dash nova PASS"})()'))
 run('screenshot',str(ROOT/'combat-check.png'))
 results.append(ev('(()=>{__gameTest.pause();if(__gameTest.state.mode!=="paused")throw Error("pause");__gameTest.pause();if(__gameTest.state.mode!=="playing")throw Error("resume");return "pause resume PASS"})()'))
 run('click','#helpBtn');run('click','#backBtn')
 results.append(ev('(()=>{const g=__gameTest;while(g.state.phase<4)g.finishWave();if(!g.enemies.some(e=>e.type==="boss"))throw Error("boss missing");return JSON.stringify(g.state)})()'))
 run('screenshot',str(ROOT/'boss-check.png'))
 results.append(ev('(()=>{const g=__gameTest;g.finishWave();if(!g.state.exitOpen)throw Error("exit missing");g.exit();if(g.state.mode!=="won")throw Error("win missing");return JSON.stringify(g.state)})()'))
 run('screenshot',str(ROOT/'win-check.png'))
 run('click','#retryBtn')
 results.append(ev('(()=>{const g=__gameTest;g.player.inv=0;g.player.hp=1;g.hurt();if(g.state.mode!=="lost")throw Error("retry flow");return "loss and retry PASS"})()'))
 results.append(ev('JSON.stringify(window.__errors)'))
 run('errors')
 # polished live combat frame, not a mockup
 run('click','#retryBtn')
 ev('(()=>{const g=__gameTest;g.player.inv=999;g.setPointer(825,420,true);for(let i=0;i<430;i++)g.step(.016);g.setPointer(825,420,true);return JSON.stringify(g.state)})()')
 run('screenshot',str(ROOT/'gameplay.png'))
 (ROOT/'verification.json').write_text(json.dumps({'status':'PASS','results':results},ensure_ascii=False,indent=2),encoding='utf-8')
finally:
 run('close')
