import * as T from 'three'
const pad=n=>String(n).padStart(2,'0')
const watch=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t)%60)+'.'+pad(Math.floor(t*100)%100)
const $=id=>document.getElementById(id)
const names=[[0,'东河大桥'],[1590,'左弯跳桥'],[1747,'滨河高架'],[2580,'拆迁街区'],[3000,'施工区'],[3410,'唐人街'],[3890,'高架铁路'],[5230,'中央公园']]
export function raceUI(g,track,keys){
  const hud=$('hud'),p=g.player,marker=new T.Vector3()
  const box=document.createElement('div')
  box.id='racing'
  box.innerHTML=`
   <div id="destination"></div>
   <div id="onRoad">
    <div id="place"><span id="pos"></span> / <b>${g.field.length}</b><div id="chrono"></div><div id="credit" hidden></div></div>
    <div id="course"><div><span id="sector"></span><span id="remain"></span></div><i><b></b></i></div>
    <div id="start"><div id="signals"><i></i><i></i><i></i><i></i><i></i></div><strong id="green">出发</strong></div>

    <div id="pilot"><canvas width="380" height="320" id="route"></canvas></div>
    <div id="gauge"><div><span id="gear"></span><b id="kmh"></b></div><div id="nitro"><i></i></div><div id="legend"><span id="tach"></span> KM/H</div></div>

    <div id="touch"><div><button data-key="KeyA">◀</button><button data-key="KeyD">▶</button></div><div><button data-key="KeyS">刹车</button><button data-key="ShiftLeft">加速</button><button data-key="KeyW">油门</button></div></div>
    <section id="finish"><div>AFTERLIGHT　 /　 城市竞速</div><strong></strong><p></p><div><button id="retry">T　再跑一次</button><button id="backGrid">X　回起点</button></div></section>
   </div>`
  hud.appendChild(box)
  for(const button of box.querySelectorAll('[data-key]')){
    button.onpointerdown=e=>{button.setPointerCapture(e.pointerId);keys.add(button.dataset.key)}
    button.onlostpointercapture=()=>keys.delete(button.dataset.key)
  }
  for(const [id,code] of [['retry','KeyT'],['backGrid','KeyX']])$(id).onclick=()=>{
    for(const evt of ['keydown','keyup'])document.dispatchEvent(new KeyboardEvent(evt,{code}))
  }
  const ctx=$('route').getContext('2d'),u=new T.Vector3(),v=new T.Vector3()
  function map(){
    ctx.setTransform(2,0,0,2,0,0)
    ctx.clearRect(0,0,190,160)
    const center=track.at(p.s,0,0,u),a=track.angle(p.s)
    const sin=Math.sin(a),cos=Math.cos(a)
    function point(s,x=0){
      track.at(s,x,0,v).sub(center)
      return [95+(v.x*cos+v.z*sin)*.435,122+(v.z*cos-v.x*sin)*.435]
    }
    ctx.lineJoin=ctx.lineCap='round'
    ctx.beginPath()
    for(let d=-65;d<238;d+=5)ctx.lineTo(...point(p.s+d))
    for(const [size,c] of [[15,'#010a13a8'],[12,'#e1f6ffd1'],[9,'#13222ddc']]){
      ctx.lineWidth=size;ctx.strokeStyle=c;ctx.stroke()
    }
    // Only live competitors appear on the timing map.
    ctx.fillStyle='#e6faff'
    for(const c of g.field.slice(1))if(!c.out&&c.s<p.s+226&&c.s>p.s-68){
      ctx.beginPath();ctx.arc(...point(c.s,c.x),2.1,0,Math.PI*2);ctx.fill()
    }
    const [x,y]=point(p.s,p.x)
    ctx.beginPath();ctx.moveTo(x,y-9);ctx.lineTo(x+6,y+6);ctx.lineTo(x,y+4);ctx.lineTo(x-6,y+6);ctx.closePath()
    ctx.strokeStyle='#381906';ctx.lineWidth=1.4;ctx.stroke();ctx.fillStyle='#ffab50';ctx.fill()
  }
  let ended=false
  function reset(){
    hud.classList.remove('near','driving')
    $('onRoad').classList.remove('wiped');$('finish').hidden=true;ended=false
  }
  function update(cam,near,distance){
    const walk=g.stage==='walk',s=p.s
    hud.classList.toggle('near',walk&&near)
    hud.classList.toggle('driving',!walk)
    if(walk){
      const dest=$('destination')
      marker.set(p.x-1.15,8.19,3).project(cam)
      const behind=marker.z>1
      const x=behind?(marker.x>0?.09:.91):T.MathUtils.clamp(.5+marker.x*.5,.1,.9)
      dest.style.left=x*100+'%'
      dest.style.top=T.MathUtils.clamp(behind?.5:.5-marker.y*.5,.2,.79)*100+'%'
      dest.textContent=(behind||Math.abs(marker.x)>.82?(x<.5?'◀  ':'▶  '):'')+'走近驾驶门　'+Math.ceil(distance)+' m'
      dest.hidden=near
      return
    }
    $('onRoad').style.opacity=T.MathUtils.smoothstep(g.entry,4.56,4.94)
    $('onRoad').classList.toggle('wiped',g.blockAge>.72)
    $('pos').textContent=pad(g.rank)
    const credit=$('credit')
    credit.hidden=!g.gold
    if(g.gold){
      credit.textContent=g.gold.toLocaleString('en-US')
      credit.style.transform='scale('+(1+.11*g.goldPulse)+')'
    }
    $('chrono').textContent=watch(g.finishTime||g.elapsed)
    const layer=s>145&&s<1590||s>1940&&s<2580
    $('sector').textContent=names.findLast(([m])=>m<=Math.max(0,s))[1]+(layer?(p.gate?' · 换层':p.level?' · 下层':' · 上层'):'')
    $('remain').textContent=(Math.max(0,s)/1000).toFixed(2)+' KM'
    $('course').querySelector('b').style.transform='scaleX('+Math.min(1,Math.max(0,s/5363.2))+')'
    $('start').hidden=g.elapsed>1.18
    $('green').hidden=!g.go
    for(const [i,el] of [...$('signals').children].entries())el.className=g.go?'ok':i<g.lights?'lit':''
    const speed=p.speed
    $('kmh').textContent=Math.round(speed*3.6)
    $('gear').textContent=p.zSpeed<-.1?'R':speed<.1?'N':p.gear
    $('nitro').firstElementChild.style.transform='scaleX('+Math.min(1,p.rpm/7800)+')'
    $('gauge').classList.toggle('surge',p.boost>.4)
    $('tach').textContent=Math.round(p.rpm/50)*50+' RPM'
    if(g.stage==='eliminated'&&!ended){
      $('finish').querySelector('strong').textContent='已淘汰'
      $('finish').querySelector('p').textContent=g.toaster+'　 /　'+watch(g.finishTime)
      if(g.gold)$('finish').querySelector('p').textContent+='　/　金币 '+g.gold
      ended=true
    }
    $('finish').hidden=g.stage!=='eliminated'||g.blockAge<1.8
    if(g.stage!=='eliminated')ended=false
    map()
  }
  return {reset,update}
}
