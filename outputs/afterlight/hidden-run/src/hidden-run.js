import * as T from 'three'
import {backwardDrive} from './hidden-path.js'
import {overhead,hatch} from './hidden-world.js'
import {makeEnding} from './hidden-staging.js'
import {makeTunnel} from './hidden-tunnel.js'
import {makePortrait} from './hidden-portrait.js'
import {makeSurface} from './hidden-surface.js'
import {makeAvatar} from './hidden-avatar.js'
import {sky} from './city.js'
const {sin,cos,PI}=Math,{clamp,smoothstep:ss,lerp,damp}=T.MathUtils
const V=(...a)=>new T.Vector3(...a)
function zone(isPark){
 const scene=new T.Scene(),sun=new T.DirectionalLight(isPark?0xffddba:0xd7edff,isPark?3.22:2.89)
 const fill=new T.HemisphereLight(isPark?0xdce6ff:0xc2f6f9,isPark?0x966a54:0x1a7049,isPark?1.19:1.32)
 const direction=isPark?V(12,36,82):V(41,79,-30)
 const uniforms={sun:{value:direction.clone().normalize()},film:{value:84},clockTime:{value:0},front:{value:0},crownGlow:{value:0}}
 const dome=sky(scene,uniforms)
 scene.fog=new T.FogExp2(isPark?0xb6a199:0x49737b,isPark?.006:.0042)
 scene.add(sun,fill,sun.target)
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.019;sun.shadow.bias=-.000102
 const volume=isPark?30:25
 Object.assign(sun.shadow.camera,{near:1,far:195,left:-volume,right:volume,top:volume,bottom:-volume})
 sun.shadow.camera.updateProjectionMatrix()
 let env
 return {scene,sun,fill,update(c,p,time){
    if(!isPark){direction.set(41,79,-30).lerp(V(12,36,82),1-ss(p.z,95,157));uniforms.sun.value.copy(direction).normalize()}
    dome.position.copy(c.position);sun.position.copy(p).add(direction);sun.target.position.copy(p)
    uniforms.film.value=84+time;uniforms.clockTime.value=time
  },prepare(renderer,hero,p){
    if(!env){
      const gen=new T.PMREMGenerator(renderer),prev=hero.visible,old=dome.position.clone()
      hero.visible=false;dome.position.copy(p)
      const skip=[]
      scene.traverseVisible(o=>{if(o.material?.transparent||o.isPoints)skip.push(o)})
      skip.forEach(o=>o.visible=false)
      try{
        env=gen.fromScene(scene,0,.16,6600,{size:128,position:p})
      }finally{
        skip.forEach(o=>o.visible=true);hero.visible=prev;dome.position.copy(old);gen.dispose()
      }
      scene.environment=env.texture;scene.environmentIntensity=isPark?.49:.29
    }
    hero.traverse(o=>{
       const m=o.material,u=m?.userData?.bridgeLighting
       if(u){m.envMap=env.texture;u.otherProbe.value=env.texture;u.probeMix.value=0;u.skyAccess.value=1}
    })
  }}
}
export function makeHidden(g,keys,sound,car,fleet,van){
 const h=backwardDrive(),{path}=h
 const hud=document.getElementById('hud')
 const notice=document.createElement('span')
 notice.className='reverse-state';hud.appendChild(notice)
 let trackSet,parkSet,upperCars,occupant,city,park,ending,upper,door,tunnel,portrait,yaw=0,pitch=0,user=0,complete=false
 function build(){
   if(city)return
   city=zone(false);park=zone(true);trackSet=new T.Group();parkSet=new T.Group();city.scene.add(trackSet);park.scene.add(parkSet)
   upper=overhead(trackSet,path);door=hatch(trackSet,path);upperCars=makeSurface(trackSet,path)
   occupant=makeAvatar(car);occupant.root.scale.setScalar(.855);occupant.root.position.set(-.446,.042,.514);occupant.root.rotation.y=PI
   tunnel=makeTunnel(trackSet,path,car);ending=makeEnding(parkSet);portrait=makePortrait()
 }
 function reset(){
   if(occupant)occupant.root.visible=false
   h.reset();sound.secret?.(null);user=pitch=yaw=0;complete=false
   if(car.parent!==fleet){fleet.add(car);fleet.children.unshift(fleet.children.pop())}
   hud.classList.remove('rail-view','award-view');notice.textContent=''
   
 }
 function controls(dt){
   const pad=g.pad
   const throttle=keys.has('KeyS')||keys.has('ArrowDown')?1:pad?.buttons?.[6]?.value||0
   const brake=keys.has('Space')||keys.has('KeyW')||keys.has('ArrowUp')?1:pad?.buttons?.[7]?.value||0
   h.step(dt,throttle,brake)
   const x=pad?.axes?.[2]||0,y=pad?.axes?.[3]||0
   if(Math.abs(x)+Math.abs(y)>.22)pan(x*dt*1.92,y*dt*1.3)
   if(user>0)user-=dt
   else {yaw=damp(yaw,0,4.6,dt);pitch=damp(pitch,0,4.6,dt)}
   return brake
 }
 function pan(x,y){
   yaw=clamp(yaw-x*1.45,-1.29,1.29);pitch=clamp(pitch-y*1.3,-.45,1.49);user=1.77
 }
 function rampHeight(s){
   return s<0?10*(1-clamp((s+36)/32.08,0,1)*h.fold):0
 }
 function onDeck(s,x=0,y=0){return path.at(s,x,y+rampHeight(s))}
 function ride(time,cam,fx,brake){
    const {s,v}=h
    upper(time,s);upperCars(time,s);door(time,s,h.fold);tunnel.update(time,Math.max(0,s),v)
    const x=h.trackOffset*(1-ss(s,-46,-30))
    const a=path.angle(s),slope=Math.atan2(onDeck(s+1.29).y-onDeck(s-1.29).y,2.58)
    const steer=(path.angle(s+4)-path.angle(s-4))*.325
    const lift=ss(s,-5,7),deflect=sin(38*time)*.0017*ss(v,5,15)
    car.position.copy(onDeck(s,x,.014+deflect));car.rotation.set(-slope,PI-a-h.initial*(1-ss(s,-46,-32)),steer*1.4,'YXZ')
    car.userData.contact.visible=true
    car.userData.struts.setScalar(.017-deflect)
    car.userData.turns.setScalar(h.wheel)
    const rpm=920+v*156
    const opening=ss(s,32,69)*(1-ss(s,1545,1624))
    car.userData.drive(-s-56,steer,brake,0,opening,time,6,v,rpm)
    occupant.root.position.x=-.446-.21*opening
    occupant.root.rotation.y=PI+.285*opening
    sound.motor({rpm,zSpeed:-v,boost:0,slip:steer,brake})
    const approach=ss(s,-46,-27),atRoof=ss(s,140,205)*(1-ss(s,334,391))
    const ball=ss(s,518,581)*(1-ss(s,619,693)),rex=ss(s,804,906)*(1-ss(s,963,1030))
    const giant=ss(s,1050,1160)*(1-ss(s,1480,1574))
    const raised=Math.max(.43*atRoof,.62*ball,.95*rex,.87*giant)
    const side=ss(s,10,61)*(1-ss(s,93,143))-.9*ss(s,693,732)*(1-ss(s,759,815))
    const sweep=1-ss(s,1620,1730),k=ss(s,1680,1740)
    const eye=onDeck(s-6.3+3.66*Math.abs(side),x+4*side,
      (2.12+1.18*(1-approach)-raised*1.09-.86*Math.abs(side))+deflect)
    eye.y=lerp(eye.y,2.1,k)
    const at=onDeck(s+5.4-4.9*Math.abs(side),x*.4,1.08+raised*5.79+.31*Math.abs(side))
    if(s<0)at.y=Math.max(at.y,car.position.y-.85)
    const climb=ss(s,-46,-36)*(1-ss(s,-36,-19))
    eye.y+=climb*1.81;eye.x+=climb*3.3;at.y+=.45*climb
    const wheel=1-ss(s,-44,-35.5)
    if(wheel>0){
       const local=(x,y,z)=>V(x,y,z).applyQuaternion(car.quaternion).add(car.position)
       eye.lerp(local(-1.78*sin(2.14),.426,1.78*cos(2.14)),wheel)
       at.lerp(local(-.803,.38,-1.304),wheel)
    }
    const crest=(a,b,w)=>ss(s,a-w,a)*(1-ss(s,b,b+w))
    const up=Math.max(crest(198,257,34)*.61,crest(422,492,45)*.86,crest(800,841,33)*.64,crest(947,957,35)*.74,crest(1118,1165,31)*.58,crest(1312,1350,43)*.91,crest(1462,1480,45)*.59)
    const close=crest(379,406,25)*(1-ss(Math.abs(yaw)+Math.abs(pitch),.1,.5))
    if(close>0){
      eye.lerp(V(-2.69,1.05,-1.36).applyQuaternion(car.quaternion).add(car.position),close)
      at.lerp(V(-.46,.98,.126).applyQuaternion(car.quaternion).add(car.position),close)
    }
    cam.position.copy(eye);cam.lookAt(at);cam.rotateY(yaw*sweep)
    cam.rotateX(clamp(pitch*sweep+up*(1-ss(Math.abs(pitch),.08,.5)),-.7,1.38))
    city.scene.fog.color.set(0x49737b).lerp(new T.Color(0xb6a199),ss(s,1678,1738))
    city.fill.color.set(0xc2f6f9).lerp(new T.Color(0xdce6ff),ss(s,1678,1738))
    city.sun.color.set(0xd7edff).lerp(new T.Color(0xffddba),ss(s,1678,1738))
    cam.rotateZ(steer*1.66-.018*side)
    cam.fov=57+6*ss(v,9,30)+9*raised-4*k+3*wheel-29*close
    fx.shot=0;fx.chassis=car;fx.motion=.15+.2*ss(v,11,35);fx.wide=.59
    fx.exposure=.9+.22*lift-.17*ss(s,1690,1731)
    fx.bloom=.097;fx.streaks=.047
 }
 function step(dt,cam,fx){
   if(!h.active){
     const p=g.player
     if(g.stage!=='race'||p.s> -10||p.zSpeed>-.65||Math.abs(p.x-1.75)>4.25)return
     build();h.begin(p)
     city.scene.add(trackSet,car);trackSet.visible=true;park.scene.add(parkSet);ending.animate(59,car);dt=0;g.branch='地下通道';hud.classList.add('rail-view')
   }
   const brake=controls(dt),t=h.film,parked=t>=60.05
   g.elapsed+=dt;g.time+=dt
   sound.secret?.(t,h.s,h.v)
   cam.near=.042;cam.far=6600
   hud.classList.toggle('award-view',parked)
   notice.textContent=!parked&&h.v<.5?'S   /   ↓　倒车':''
   if(!parked){
     document.getElementById('kmh').textContent=Math.round(h.v*3.6)
     document.getElementById('gear').textContent='R'
     document.getElementById('tach').textContent=Math.round((920+h.v*156)/50)*50+' RPM'
     document.getElementById('nitro').firstElementChild.style.transform='scaleX('+(.13+h.v*.02)+')'
   }
   occupant.root.visible=t<71.95
   if(occupant.root.visible){if(parked){occupant.root.position.x=-.446;occupant.root.rotation.y=PI}occupant.update(-13);occupant.head.rotation.y=1.04+.26*sin(t*1.2);occupant.head.rotation.x=-.14-.37*ss(h.s,860,930)*(1-ss(h.s,1450,1650))}
   if(h.stage==='visor'){
     const k=ss(t,129.25,132.37)
     van.update({camera:cam,time:g.time,t:11.2-3.22*k,wear:1-k,aspect:cam.aspect})
     fx.exposure=.17+.84*ss(t,129.06,130.07);fx.motion=.22;fx.bloom=.093
     complete=t>132.71
     return {scene:van.scene,key:'return-van'}
   }
   fx.dusk=true
   const zone=parked?park:city
   if(parked){
     if(car.parent!==park.scene)park.scene.add(trackSet,parkSet,car)
     trackSet.visible=t<66.6
     if(trackSet.visible){upper(g.time,1740);tunnel.update(g.time,1740,0)}
     const m=ending.animate(t,car);h.apronV=m.speed
     sound.motor(t<73?{zSpeed:-m.speed,rpm:1100+156*m.speed,boost:0,brake:m.braking,slip:m.slip}:null)
     if(t>=105.8&&t<110){
       fx.dusk=false;portrait.update(t,cam,fx);return {scene:portrait.scene,key:'through-glass'}
     }
     ending.view(t,cam,car,fx)
     fx.exposure=(.95+.37*ss(t,82,87)-.31*ss(t,119,121))*(1-.88*ss(t,128.65,129.06))
     fx.bloom=.096;fx.streaks=.039
     fx.sunDirection=V(12,36,82).normalize()
   }else {
     if(h.s>1580&&parkSet.parent!==city.scene)city.scene.add(parkSet)
     ride(g.time,cam,fx,brake)
   }
   cam.updateProjectionMatrix();cam.updateMatrixWorld()
   const center=parked&&t>72?V(0,0,-5):car.position
   zone.update(cam,center,g.time)
   fx.bindHero=renderer=>{
     zone.prepare(renderer,car,parked?V(0,1.68,-12):onDeck(Math.max(h.s,0),0,1.6))
     if(!parked&&h.s>0)tunnel.prepare(renderer,cam)
   }
   return {scene:zone.scene,key:(parked?'garden-':'under-')+fx.shot}
 }
 function reverseSpeed(){return h.film>=60.05?-(h.apronV||0):-h.v}
 function inspect(){
   return {hidden:h.active?h.stage:null,won:h.score>0,key:h.key,score:h.score,passed:h.passed,underground:h.active?h.s:null,
     ...(h.active?{stage:h.stage,s:h.s,film:h.film,gear:'R',speed:h.stage==='park'||h.stage==='visor'?h.apronV||0:h.v,v:reverseSpeed(),rpm:h.film>=60.05?1100+156*(h.apronV||0):920+h.v*156,
      y:car.position.y,position:car.position.toArray(),fold:h.fold}: {})}
 }
 // Compile the two branches offscreen while the loading veil is still in place.
 async function prime(cam,lens,next){
   build()
   const saved={time:g.time,elapsed:g.elapsed,pad:g.pad}
   const render=()=>{
      const fx={motion:0,bloom:.08}
      const shot=step(0,cam,fx)
      if(shot)lens.render({...shot,cam,fx},0,{},()=>{})
   }
   try{
      h.begin(g.player);h.s=-40;h.fold=.3
      city.scene.add(car);occupant.root.visible=true
      render();await next()
      for(const s of [234,945,1345]){
        Object.assign(h,{stage:'rail',s,fold:1,v:32,film:12.1+s/1740*47.95})
        render()
      }
      await next()
      for(const film of [61.75,74.7,93,107,113,126.9]){
        h.stage='park';h.s=1740;h.film=film
        render()
      }
      await next()
   }finally{
      Object.assign(g,saved);reset();h.age=0
   }
 }
 return {step,pan,reset,inspect,prime,get active(){return h.active},get complete(){return complete}}
}