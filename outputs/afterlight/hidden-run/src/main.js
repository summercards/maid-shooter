import * as T from 'three';
import {createRace} from './race.js';
import {sample,neutral} from './sample.js';
import {initPhysics} from './race-engine.js';
import {createVan} from './van.js';
import {createOrbit} from './orbit.js';
import {createAerial} from './aerial.js';
import {createCity} from './city.js';
import {route} from './transitions.js';
import {createLens} from './lens.js';
import {createGames} from './games.js';
import {createRink} from './rink.js';
import {createRoulette} from './roulette.js';
import {cityHaze} from './gaussian.js';
import {score} from './audio.js';
import {createExploration} from './explore.js';

const $=id=>document.getElementById(id), opt=new URLSearchParams(location.search);
const canvas=$('view'),hud=$('hud'),panel=$('panel'),load=$('loading'),action=$('engage');
const waitFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
const {clamp,smoothstep,damp}=T.MathUtils;
const END=2521/30;
const chapters=[
 ['idle','移动工坊',-1,0],['wear','戴上头显',0,5.35],['orbit','绿洲入口',11.18,17.12],
 ['blocks','方块城堡',22.25,25.38],['sport','运动星球',27.81,31.12],['storm','风暴竞速',36.84,39.61],
 ['rink','冰球场',43.9,44.9],['aerial','度假星球',50,52.38],['roulette','轮盘世界',62.8,64.56],
 ['core','星系核心',74.67,75.42],['city','城市生成',77+19/30,81.4],['walk','起跑线',END,END+.01]
].map(([id,name,at,sample])=>({id,name,at,sample}));
const stamp=t=>[Math.floor(Math.max(0,t)/60),Math.floor(Math.max(0,t)%60)].map(x=>String(x).padStart(2,'0')).join(':');
const flying=()=>mode!=='walk'&&mode!=='idle';
const sound=score(),states={};
let race,camera,renderer,lens,explore,quality=matchMedia('(pointer:coarse)').matches?0:2;
let mode='idle',paused=false,invisible=neutral||opt.get('hud')==='0',page=0,time=0,t=0,then=0;
let yaw=0,pitch=0,xLook=0,yLook=0,lastInput=0,ready=false,focusPointer;
let width,height,renderScale=1,frameTotal=0,frameCount=0,filterUntil=0;
const down=new Set();
let probeExposure=0;
let opening=false,roomTime=0,landing=false;

function size(preview=false){
  let w=preview?480:innerWidth,h=preview?200:innerHeight;
  if(preview||(!opening&&flying())){
    w=Math.min(w,h*2.4);h=w/2.4;
  }
  canvas.style.width=w+'px';canvas.style.height=h+'px';
  const dpr=preview?1:Math.min(devicePixelRatio,[1,1.25,1.65][quality],Math.sqrt([930000,2000000,3900000][quality]/(w*h)))*renderScale;
  width=Math.max(2,Math.floor(w*dpr/2)*2);
  height=Math.max(2,Math.floor(h*dpr/2)*2);
  camera.aspect=w/h;camera.updateProjectionMatrix();
  renderer.setSize(width,height,false);
  lens.size(width,height,preview||quality===0||renderScale<.77?0:quality===1?2:4);
  filterUntil=time+2.4;frameTotal=frameCount=0;
}
function adjust(dt){
  if(time<filterUntil||dt>.19||opt.has('verify'))return;
  frameTotal+=dt;frameCount++;
  if(frameTotal<2.4)return;
  // Keep the route in seconds on slower GPUs; reduce resolution before dropping frames.
  const fps=frameCount/frameTotal;
  frameTotal=frameCount=0;
  if(fps<29&&renderScale>.6){renderScale=Math.max(.57,renderScale*.8);size();}
  else if(fps>55&&renderScale<.99){renderScale=Math.min(1,renderScale+.08);size();}
}
function setQuality(value){
  quality=value;renderScale=1;
  Array.from($('quality').children).forEach((el,i)=>el.classList.toggle('active',i===value));
  size();
}
function updateSound(){
  $('audio').firstElementChild.firstElementChild.setAttribute('href',sound.muted?'#sound-off':'#sound-on');
  $('audio').title=sound.muted?'开启声音 M':'静音 M';$('volume').value=sound.muted?0:100*sound.volume;
}
function toggleSound(){sound.init();if(sound.volume===0)sound.setVolume(.66);else sound.toggle();updateSound();}
function fullscreen(){
  const p=document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.();
  p?.catch(()=>{});
}
function toggleHud(){
  invisible=!invisible;hud.classList.toggle('hide',invisible);
  $('overlay').textContent=invisible?'关':'开';
}
function stopMotion(){
  down.clear();focusPointer=null;race?.release();
  if(explore){explore.keys.clear();explore.joy.set(0,0);}
  $('pad').firstElementChild.style.transform='';
}
function pause(value){
  if(!ready)return;
  paused=value;panel.hidden=!paused;hud.hidden=paused;
  if(paused){$('scrub').value=mode==='idle'?0:Math.min(t,END);$('elapsed').textContent=stamp(+$('scrub').value);}
  if(paused&&document.pointerLockElement)document.exitPointerLock();
  stopMotion();sound.pause(paused);
  if(!paused){sound.init();canvas.focus();then=performance.now();}
  requestAnimationFrame(()=>{lastInput=time;});
}
function change(next,at,manual=false){
  const before=mode;
  mode=next;page=chapters.findIndex(c=>c.id===mode);t=at??Math.max(0,chapters[page].at);
  if(before==='walk'||mode==='walk')race.reset();
  action.querySelector('span').textContent=mode==='walk'?'上车':'戴上头显';
  if(mode==='walk'){explore.reset();camera.fov=states.city.start.fov;}
  if(mode!=='walk'&&document.pointerLockElement)document.exitPointerLock();
  if(manual||before==='idle'||before==='walk'||mode==='walk'){
    stopMotion();xLook=yLook=0;
    if(mode!=='wear')yaw=pitch=0;
    lastInput=time-5;
  }
  hud.className=(flying()?'flight still':mode)+(invisible?' hide':'');
  $('number').textContent=String(page+1).padStart(2,'0');$('location').textContent=chapters[page].name;
  $('overlay').textContent=invisible?'关':'开';
  Array.from($('chapters').children).forEach((button,i)=>button.classList.toggle('active',i===page));
  const movingBars=opening;
  landing=before==='city'&&mode==='walk'&&!manual;
  opening=before==='idle'&&mode==='wear'&&t<1.5&&Math.abs(innerWidth/innerHeight-2.4)>.001;
  if(mode==='wear'&&before==='idle')roomTime=time;
  if(!opening&&(movingBars||before==='walk'||mode==='walk'||(before==='idle')!==(mode==='idle'))){canvas.style.clipPath='';size();}
  if(manual)pause(false);
}
function interact(){
  if(!ready||paused)return;
  sound.init();
  if(mode==='idle')change('wear');else if(mode==='walk')race.board(camera);
}
function next(){
  if(paused||!flying())return;
  change(chapters[page+1].id,undefined,true);
}
function turn(dx,dy){
  if(paused||mode==='wear')return;
  const ratio=1.82/Math.max(530,Math.min(1100,innerHeight));
  if(mode==='walk'){
    if(race.driving)race.pan(dx*ratio,dy*ratio);
    else explore.turn(-dx*ratio,-dy*ratio);
    return;
  }
  const idle=mode==='idle';
  xLook=clamp(xLook-dx*ratio,idle?-1.18:-.91,idle?1.18:.91);
  yLook=clamp(yLook-dy*ratio,idle?-.24:-.58,.57);
}
function controls(){
  window.addEventListener('resize',()=>size());
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&!paused&&mode!=='idle')pause(true);
    if(mode==='idle')sound.pause(paused||document.hidden);
    then=performance.now();
  });
  window.addEventListener('blur',stopMotion);
  document.addEventListener('fullscreenchange',()=>{
    $('fullscreen').querySelector('use').setAttribute('href',document.fullscreenElement?'#screen-off':'#screen-on');
  });
  document.addEventListener('keydown',e=>{
    const c=e.code;
    if(e.ctrlKey||e.altKey||e.metaKey)return;
    if(['Space','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(c)&&e.target.tagName!=='INPUT')e.preventDefault();
    if(e.repeat)return;
    if(c==='Escape'||c==='KeyP'||(c==='Space'&&paused&&e.target.tagName!=='INPUT')){pause(!paused);return;}
    if(c==='KeyV'&&!e.repeat){
      const version=new URL(location.href)
      version.searchParams.set('look',sample?'old':'new')
      location.href=version.href
      return
    }
    if(c==='KeyM')toggleSound();
    if(c==='KeyF')fullscreen();
    if(c==='KeyH')toggleHud();
    if(paused)return;
    if(c==='Enter'&&e.target.tagName==='BUTTON')return;
    sound.init();
    down.add(c);
    if(c==='KeyN')next();
    if(c==='KeyE'||c==='Enter')interact();
    if(mode==='walk'&&race.driving){
      if(c==='KeyR'&&race.eliminated)race.restart();
      if(c==='KeyT')race.restart();
      if(c==='KeyX')change('walk',END,true);
      return;
    }
    if(c==='Space'){
      if(mode==='walk')explore.jump();
      else if(mode==='idle')interact();
      else pause(true);
    }
    if(mode==='walk')explore.keys.add(c);
  });
  document.addEventListener('keyup',e=>{down.delete(e.code);explore.keys.delete(e.code);});
  canvas.addEventListener('pointerdown',e=>{
    if(paused)return;
    sound.init();lastInput=time;
    if(e.button!==0)return;
    if(mode==='walk'&&!race.driving&&e.pointerType==='mouse'){
      if(race.atDoor){interact();return}
      if(document.pointerLockElement===canvas)return
      if(canvas.requestPointerLock){
        canvas.focus()
        canvas.requestPointerLock()?.catch(()=>{})
      }
    }
    if(document.pointerLockElement)return;
    focusPointer={id:e.pointerId,x:e.clientX,y:e.clientY,dist:0};
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('contextmenu',e=>{
    e.preventDefault();
    if(mode==='walk'&&!paused&&!race.driving){
      if(document.pointerLockElement)document.exitPointerLock();
      else canvas.requestPointerLock?.()?.catch(()=>{});
    }
  });
  document.addEventListener('pointermove',e=>{
    lastInput=time;
    if(document.pointerLockElement===canvas){turn(e.movementX,e.movementY);return;}
    if(focusPointer?.id!==e.pointerId)return;
    const dx=e.clientX-focusPointer.x,dy=e.clientY-focusPointer.y;
    focusPointer.x=e.clientX;focusPointer.y=e.clientY;focusPointer.dist+=Math.hypot(dx,dy);
    turn(dx,dy);
  });
  canvas.addEventListener('pointerup',e=>{
    if(focusPointer?.id!==e.pointerId)return;
    if(document.pointerLockElement===canvas){focusPointer=null;return}
    if(focusPointer.dist<7&&mode==='idle'&&Math.abs(e.clientX/innerWidth-.5)<.26&&e.clientY>innerHeight*.53)interact();
    else if(focusPointer.dist<7&&mode==='walk'){canvas.focus();interact();}
    focusPointer=null;race.release();
  });
  canvas.addEventListener('pointercancel',()=>{focusPointer=null;race.release();});
  $('audio').onclick=toggleSound;$('fullscreen').onclick=fullscreen;
  $('menu').onclick=()=>pause(true);$('resume').onclick=$('close-menu').onclick=()=>pause(false);
  $('reset').onclick=()=>change('idle',0,true);
  action.onclick=interact;$('next').onclick=next;
  $('volume').oninput=e=>{sound.setVolume(+e.target.value/100);updateSound();};
  $('overlay').onclick=toggleHud;
  Array.from($('quality').children).forEach((btn,i)=>btn.onclick=()=>setQuality(i));
  const scrub=$('scrub');
  scrub.oninput=()=>{$('elapsed').textContent=stamp(+scrub.value);};
  scrub.onchange=()=>{
    const at=+scrub.value,chapter=chapters.findLast(c=>c.at<=at);
    change(chapter.id,at,true);
  };
  const pad=$('pad');
  function axis(e){
    const r=pad.getBoundingClientRect();
    explore.joy.set((e.clientX-r.left-50)/39,(e.clientY-r.top-50)/39).clampLength(0,1);
    pad.firstElementChild.style.transform='translate('+explore.joy.x*30+'px,'+explore.joy.y*30+'px)';
  }
  pad.onpointerdown=e=>{pad.setPointerCapture(e.pointerId);axis(e);};
  pad.onpointermove=e=>{if(pad.hasPointerCapture(e.pointerId))axis(e);};
  pad.onpointerup=pad.onpointercancel=()=>{explore.joy.set(0,0);pad.firstElementChild.style.transform='';};
  $('jump').onpointerdown=explore.jump;
}
function draw(id,shot,dt,pre=false){
  const link=route(id,shot);
  if(opening&&shot>=1.5){opening=false;canvas.style.clipPath='';size();}
  const sample=spec=>sampleWorld(spec,shot,dt,pre);
  const a=sample(link.first);
  if(link.second){
    const inv=.5/Math.tan(camera.fov*Math.PI/360);
    link.x=clamp(Math.tan(yaw)*inv/camera.aspect,-.42,.42);
    link.y=clamp(-Math.tan(pitch)*inv,-.45,.45);
  }
  lens.render(a,id==='idle'?time:shot,link,sample);
  probeExposure=a.fx.exposure;
}
function sampleWorld({id,variant,key},shot,dt,pre){
  const state=states[id];
  const wear=id==='wear'?clamp((shot-7.95)/3.25,0,1):0;
  const fx={bloom:.085,exposure:1};
  const seg=id==='idle'?-1:shot;
  const gain=id==='wear'?1-smoothstep(shot,0,.58):id==='city'?1-smoothstep(shot,82,84):1;
  const clock=id==='idle'?time:id==='wear'?shot+roomTime:shot;
  if(landing&&id==='walk'){
    const k=1-smoothstep(shot-END,0,1.17);
    const x=k*Math.max(0,1-2.4/camera.aspect)*50,y=k*Math.max(0,1-camera.aspect/2.4)*50;
    canvas.style.clipPath=k?'inset('+y+'% '+x+'%)':'';
    if(!k)landing=false;
  }
  if(id==='walk'&&!race.driving)explore.step(dt,camera,Math.max(0,shot-END),!pre);
  if(id==='city'||id==='walk'){
    fx.bloom=.07;fx.exposure=.87;fx.motion=.2;
    const branch=race.step(id,shot,dt,camera,pre,fx,variant==='arrival');
    if(branch)return {...branch,cam:camera,fx};
  }
  state.update({camera,drive:id==='walk'||variant==='arrival'?race.drive:undefined,variant,time:clock,t:seg,wear,yaw:yaw*gain,pitch:pitch*gain,aspect:camera.aspect});
  if(id==='city'||id==='walk')state.haze(shot,smoothstep(shot,78.5,82.41)*(id==='walk'?1-smoothstep(race.drive.s,220,892):1));
  if(id==='city'){camera.rotateY(yaw*gain);camera.rotateX(pitch*gain);}
  const peak=(center,a,b=a)=>1-smoothstep(Math.abs(shot-center),0,shot<center?a:b);
  if(id==='wear'){
    if(opening){
      const k=smoothstep(shot,0,1.48),aspect=camera.aspect;
      const insetX=50*k*Math.max(0,1-2.4/aspect),insetY=50*k*Math.max(0,1-aspect/2.4);
      canvas.style.clipPath='inset('+insetY+'% '+insetX+'%)';
      const inspect=T.MathUtils.smootherstep(shot,0,.97)*(1-T.MathUtils.smootherstep(shot,1.74,3.09));
      const target=2*Math.atan(Math.tan((48-4*inspect)*Math.PI/360)*Math.max(1,2.4/aspect))*180/Math.PI;
      camera.fov=T.MathUtils.lerp(camera.fov,target,k);
      camera.updateProjectionMatrix();
    }
    fx.blur=.54*smoothstep(shot,10.12,11.18);
    fx.motion=.25;fx.exposure=1-.15*smoothstep(shot,0,1.25)-.24*peak(10.85,.61,.44);
  }
  if(id==='orbit'){
    fx.flare=variant===1?(1.02+2.61*peak(15.96,.23,.34))*(1-smoothstep(shot,19.95,20.76)):0;
    fx.bloom=.115+peak(16.31,1,4)*.09;
    fx.blur=peak(15.1,2.42,1.1)*1.24+.85*peak(21.67,1.9,.6);
    fx.exposure=.64+.31*smoothstep(shot,13.21,13.67)+.81*peak(15.98,.13,.34);
  }
  if(['blocks','sport','storm'].includes(id)){
    fx.blur=.13+.61*peak(22.38,.48,.8)+.42*peak(27.78,.69,.32)+.4*peak(29.33,.97,.88)+.51*peak(37.38,.69,.84);
    fx.blur+=.34*(peak(29.83,.31)+peak(36.84,.41));
    fx.bloom=id==='blocks'?.058:.084;
    if(id==='sport'&&variant===2){
      fx.streaks=(.49+.48*peak(29.88,.47,.91))*(1-smoothstep(shot,35.95,36.76));
      fx.bloom+=.066*peak(29.93,.45,.87);
    }
    fx.blur+=.54*peak(43.88,.56,.32);
  }
  if(id==='rink'){
    fx.bloom=.107+.068*peak(49.84,.31,.32);
    fx.exposure=1-.27*peak(49.48,.52,.31);
    fx.blur=.16+.89*peak(46.62,.79,.51)+.94*peak(48.78,1.33,1.25);
  }
  if(id==='aerial'){
    fx.bloom=.069+.065*peak(50,.4);
    fx.blur=.074+.4*peak(53.95,.42)+.34*peak(58.73,.68);
  }
  if(id==='roulette'){
    fx.exposure=.77;fx.blur=.15+.38*peak(68.81,3.14,1.28)+.54*peak(73.38,.69,1.29);
  }
  if(id==='core'){fx.solar=true;fx.bloom=.099+.067*peak(77.53,.46,.36);fx.flare=.31;fx.heat=.62;fx.blur=.15+smoothstep(shot,76.81,77.6);}

  return {scene:state.scene,cam:camera,fx,key};
}

function frame(now){
  const delta=Math.min(.3,Math.max(0,(now-then)*.001));then=now;
  if(!paused){
    time+=delta;t+=delta;
    if(mode==='walk'&&race.complete)change('idle',0);
    if(flying()&&t>=chapters[page+1].at)change(chapters[page+1].id,t);
    const side=Number(down.has('ArrowRight'))-Number(down.has('ArrowLeft')),rise=Number(down.has('ArrowDown'))-Number(down.has('ArrowUp'));
    if((side||rise)&&!(mode==='walk'&&race.driving))turn(side*delta*790,rise*delta*720);
    if(flying()){
      if(!focusPointer&&!side&&!rise){xLook=damp(xLook,0,2.2,delta);yLook=damp(yLook,0,2.2,delta);}
      hud.classList.toggle('still',time-lastInput>2.07);
      $('rail').firstElementChild.style.transform='scaleX('+(t/END)+')';
    }
    yaw=damp(yaw,xLook,14,delta);pitch=damp(pitch,yLook,14,delta);
    draw(mode,t,delta);
    const family=({blocks:'aerial',sport:'orbit',storm:'city',rink:'orbit',roulette:'orbit',core:'orbit'})[mode]||mode;
    sound.tick(family,time,mode==='walk'?t-END:t);
    adjust(delta);
  }
  requestAnimationFrame(frame);
}

async function boot(){
  await initPhysics();
  renderer=new T.WebGLRenderer({canvas,powerPreference:'high-performance',antialias:false,alpha:false});
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  camera=new T.PerspectiveCamera(68,2.4,.012,6600);lens=createLens(renderer);
  size(true);
  for(let i=0;i<chapters.length;i++){
    const {id,name,at,sample}=chapters[i];
    load.querySelector('small').textContent='正在构建'+name+'　·　'+String(i+1).padStart(2,'0')+' / 12';
    await waitFrame();
    if(id==='idle')states.wear=states.idle=createVan();
    if(id==='orbit')states.core=states.orbit=createOrbit();
    if(id==='blocks')states.blocks=states.sport=states.storm=createGames();
    if(id==='rink')states.rink=createRink();
    if(id==='aerial')states.aerial=createAerial();
    if(id==='roulette')states.roulette=createRoulette();
    if(id==='city'){
      states.walk=states.city=createCity();states.city.haze=cityHaze(states.city.scene);
      explore=createExploration(states.city,sound);
      race=createRace(states.city,sound,down,states.idle);
    }
    // Warm the GPU variants in a hidden low-resolution pass. No images are captured or stored.
    draw(id,sample,0,true);
    for(const sec of ({orbit:[12],sport:[28.82],rink:[47.66],aerial:[56,61],roulette:[74.1],city:[83.66]})[id]||[])draw(id,sec,0,true);
    const btn=document.createElement('button');
    btn.innerHTML='<b>'+String(i+1).padStart(2,'0')+'</b><span>'+name+'</span><small>'+(i===0?'起点':stamp(at))+'</small>';
    btn.onclick=()=>change(id,undefined,true);
    $('chapters').appendChild(btn);
  }
  load.querySelector('small').textContent='正在准备赛道与终点公园';
  await race.prime(camera,lens,waitFrame);
  draw('wear',11.16,0,true);
  setQuality(quality);
  controls();
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();pause(true);});
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  document.title='余晖 · 逆向通道  |  '+(sample?'光影样板':'原版')+'  |  V 切换版本'
  const shot=Number(opt.get('t'));
  const start=chapters.find(c=>c.id===opt.get('scene'))||(opt.has('t')?chapters.findLast(c=>c.at<=shot):null)||(document.documentElement.hasAttribute('data-race')?chapters.at(-1):chapters[0]);
  change(start.id,opt.has('t')&&isFinite(shot)?clamp(shot,0,END):undefined);
  draw(mode,t,0);
  await waitFrame();hud.hidden=false;ready=true;then=performance.now();
  load.style.opacity=0;setTimeout(()=>load.hidden=true,430);
  if(opt.has('verify'))window.inspectJourney=()=>({mode,page,t,time,yaw,pitch,paused,race:race.inspect(),position:camera.position.toArray(),rotation:camera.quaternion.toArray(),exposure:probeExposure,fov:camera.fov,width,height});
  requestAnimationFrame(frame);
}
boot().catch(err=>{
  console.error(err);load.querySelector('small').textContent='无法启动，请使用开启硬件加速的 WebGL 2 浏览器。';
  load.querySelector('div').hidden=true;
});
