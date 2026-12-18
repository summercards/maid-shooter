import * as T from 'three'
import {makePark} from './hidden-park.js'
import {makeWizard} from './hidden-wizard.js'
import {makeAvatar} from './hidden-avatar.js'
import {floatingTable,capsule} from './hidden-score.js'
import {randomStream,SplatBuilder} from './gaussian.js'
import {skyline} from './hidden-world.js'
const {sin,cos,PI}=Math,{smoothstep:ss,lerp,clamp}=T.MathUtils,V=(...a)=>new T.Vector3(...a)
const stages=[
 [60.05,0,95],[61,0,81],[62.3,-.15,69],[64.2,0,54],[66.7,0,27],[67.55,.7,20.6],
 [68.46,7.9,15.4],[69.36,15.1,8.3],[70.5,16.1,-4.3],[71.4,10.7,-14.2],[72.54,6,-16],[74,6,-16]]
function series(knots,t){
 const i=Math.max(0,Math.min(knots.length-2,knots.findLastIndex(k=>k[0]<=t)))
 const [a,b,c,d]=[knots[Math.max(0,i-1)],knots[i],knots[i+1],knots[Math.min(knots.length-1,i+2)]]
 const w=c[0]-b[0],k=clamp((t-b[0])/w,0,1)
 return b.slice(1).map((v,j)=>{
   const l=j+1
   if(v===c[l])return v
   return lerp(v,c[l],k*k*(3-2*k))+w*k*(1-k)*((1-k)*(c[l]-a[l])/(c[0]-a[0])-k*(d[l]-b[l])/(d[0]-b[0]))
 })
}
function outOfCar(t){
 return series([[71.8,5.49,.08,-16.44,-1.57],[72.6,5.95,.27,-16.82,-2.92],
  [73.5,6,.012,-17.62,-2.66],[74.7,5.45,.012,-18,-1.93],[76.9,2.6,.012,-17.42,-1.2],
  [79,-.12,.012,-16.23,-.52],[81,-1.5,.012,-14,-.23],[83,-1.04,.016,-11.56,.39],
  [86,0,.055,-8.48,.12],[89.9,0,.055,-7.87,0],[90.7,0,.055,-8.16,0],
  [92.3,0,.055,-7.6,0],[100.5,0,.055,-7.5,0],[104,0,.055,-7.25,0],[116,0,.055,-7.25,0],[119.9,0,.055,-7.62,0]],t)
}
function driftSmoke(parent){
 const random=randomStream(441),smoke=[]
 for(let j=0;j<8;j++){
   const puff=new SplatBuilder(),time=70.13+j*.32,[x,z]=series(stages,time)
   const group=new T.Group();parent.add(group)
   for(let i=0;i<68;i++){
     const k=random(),r=.35+random()*.65
     puff.add(x+(random()-.5)*3.6,k*.72+.18,z+(random()-.5)*3.7,r,r*.55,r,[0,random(),.23],.79,.811,.856,.09)
   }
   smoke.push([group,puff.finish(group,true),time])
 }
 return t=>smoke.forEach(([g,fn,fire])=>{
   const u=t-fire;g.visible=u>0&&u<7
   if(g.visible){g.position.set(.46*u,.24*u,-.29*u);fn(u,.42*ss(u,0,.35)*(1-ss(u,.68,6.7)))}
 })
}
export function makeEnding(parent){
 const park=makePark(parent),smoke=driftSmoke(parent)
 const wizardBase=new T.Group()
 wizardBase.position.set(0,.05,-5.75);wizardBase.rotation.y=PI;parent.add(wizardBase)
 const wiz=makeWizard(wizardBase),hero=makeAvatar(parent)
 const score=floatingTable(parent),scroll=capsule(parent)
 const coords=[],r=randomStream(867)
 for(let i=0;i<68;i++){
   const a=i*PI/34,q=167+r()*63
   coords.push([V(cos(a)*q,-1,sin(a)*q),13+r()*19,18+r()*82,18+r()*13,-a])
 }
 skyline(parent,coords,1982)
 const aura=new T.PointLight(0xffbb79,0,5,1.55);parent.add(aura)
 aura.position.set(.36,2,-6.77)
 const shaft=new SplatBuilder()
 for(let i=0;i<85;i++){
   const x=3.95*(r()-.5),z=2.1*(r()-.5)
   shaft.add(x+.43,2.4,-5.43+z,.12+r()*.6,3.84,.2+r()*.35,[.42,0,-.267],1.23,.99,.72,.018)
 }
 const shine=shaft.finish(parent)
 function animate(t,car){
   park.update(t);score(t);scroll(t);smoke(t)
   const [x,z]=series(stages,t),[x0,z0]=series(stages,Math.min(72.39,t)-.04),[x1,z1]=series(stages,Math.min(72.39,t)+.04)
   const elapsed=clamp((t-60.05)/2.12,0,1),air=4*elapsed*(1-elapsed)
   const bounce=ss(t,62.07,62.17)*Math.exp(-Math.max(0,t-62.17)*7)*sin((t-62.17)*17)
   const braking=ss(t,70.3,71.62),speed=Math.hypot(x1-x0,z1-z0)/.08*(1-ss(t,72.32,72.54))
   const yaw=Math.atan2(x1-x0,z1-z0)
   car.position.set(x,.027+air*2.69+.107*bounce,z)
   car.rotation.set(.22*air*cos((t-60.05)*1.48)-.042*bounce,yaw+.41*sin(PI*ss(t,70.15,72.42)),.018*air-.07*sin(PI*ss(t,69.46,72.84)),'YXZ')
   car.userData.contact.visible=air<.1
   car.userData.struts.setScalar(.016-.06*air-.034*bounce)
   const u=Math.min(72.54,t)-60.05
   const last=car.userData.onApron
   if(last&&last.t<t&&last.t>t-.34)car.userData.turns.addScalar(Math.hypot(x-last.x,z-last.z)/.357)
   car.userData.onApron={x,z,t}
   const door=ss(t,71.93,72.79)*(1-ss(t,77.7,79.06))
   car.userData.drive(-1740-u*10,.22*sin(PI*ss(t,67,72)),braking,0,door,t,t<72?6:0,speed,1200+speed*215)
   const player=outOfCar(t)
   hero.root.scale.setScalar(.855+.145*ss(t,72.25,73.65));hero.root.visible=t>=71.95;hero.root.position.fromArray(player);hero.root.rotation.y=player[3]
   if(t>71.95)hero.update(t-85)
   wiz.update(t-85)
   if(t>=105.65){
     const pos=hero.hand.getWorldPosition(V())
     pos.y+=.032
     wiz.key.position.lerp(wizardBase.worldToLocal(pos),ss(t,105.65,106.43))
     wiz.key.rotation.z=-.61*ss(t,106.58,110)
   }
   const power=ss(t,82,87)*(1-ss(t,117,121))
   shine(t,power*.86);aura.intensity=.91*power
   return {speed,braking,slip:braking*(1-ss(t,72.41,73.1))}
 }
 function view(t,cam,car,fx){
  const p=car.position
  const lens=(xyz,target,fov)=>{
    cam.position.fromArray(xyz)
    cam.lookAt(...target)
    cam.fov=fov
  }
  const shot=(...frames)=>{
   const v=series(frames,t)
   lens(v.slice(0,3),v.slice(3,6),v[6])
  }
  fx.wide=.18;fx.motion=.19
  if(t<61.24){
    const q=ss(t,60.05,61.24)
    lens([p.x+1.24*q,2.1+q*2.19,p.z+6.3+q*2.5],[0,1+q*2.64,p.z-7],59-q*13)
  }else if(t<63.21){
    lens([1.21,1.32,p.z-9.5],[1,4.73+2.4*ss(t,61.24,62.97),p.z+3.1],53)
  }else if(t<66.87){
    shot([63.21,.23,.87,77,0,4.68,54,33],[64.36,0,2.21,74,0,5.28,54,36],[66.87,-.29,13.6,62.55,0,1.18,29.7,49])
  }else if(t<80.1){
    shot([66.87,43,35,-39,0,.08,2,45],[69,33,28,-37,1,0,1,44],
    [72,19,23,-36,4,0,-6,42],[74.5,10,11,-33,3,.95,-12,45],
    [76,8,4.45,-30.4,3.18,1.38,-16,45],[78,3.82,2.51,-27.85,3,1.04,-16,43],[80.1,-3.37,1.74,-22.13,.02,1,-15,41])
  }else if(t<90.36){
    shot([80.1,-7.47,1.61,-17.2,-.92,1.18,-14.94,40],[81.94,-1.08,1.44,-17.92,-1,1.13,-13.25,43],
    [83.44,-.04,.67,-11.45,0,.29,-5.75,46],[85.33,0,.55,-10.36,0,1.22,-5.75,42],
    [88.65,.28,1.04,-8.15,0,1.53,-5.75,34],[90.36,.2,1.31,-7.27,0,1.73,-5.88,32])
    if(t>82.88)hero.root.visible=false
  }else if(t<99.9){
    shot([90.36,2.73,3.12,-4.87,0,1.17,-6.86,42],[93,2.14,2.93,-5.06,0,1.09,-6.76,40],[99.9,1.64,2.54,-5.05,.04,1.16,-6.9,40])
  }else if(t<102.87){
    const k=ss(t,100.33,102.85)
    lens([.39,1.03,-7.54+.11*k],[.10,1.794,-6.12-.22*k],43-6*k);hero.root.visible=false
  }else if(t<105.8){
    shot([102.87,1.37,2.91,-5.23,.08,1.52,-6.73,40],[105.8,.83,2.15,-6.13,.144,1.62,-6.83,40])
  }else if(t<114.93){
    shot([105.8,.73,1.63,-7.69,-.16,1.792,-6.12,28],[110,.65,1.63,-7.58,-.16,1.812,-6.18,27],[114.93,.42,1.632,-7.25,-.054,1.836,-6.14,24])
  }else if(t<118.48){
    shot([114.93,6.35,1.08,-5.66,4.6,.79,-5.56,30],[116.38,6.21,1.05,-5.66,4.6,.9,-5.57,30],[118.48,6.18,1.13,-5.7,4.6,1.05,-5.58,32])
  }else{
    shot([118.48,6.25,1.56,-11.81,0,1.33,-6.39,32],[119.45,5,1.93,-11.9,-2.6,4.44,-1.23,38],
    [120.8,1.4,2.17,-11.29,.21,18.1,24,48],[122.18,.45,2.5,-9.24,0,28.85,24,34],
    [125,0,2.5,-8.5,0,29.2,24,28],[129.05,-.42,3.21,-8,0,29.22,24,27])
  }
  if(t>85.5&&t<118.48){
    const range=t<90.36?cam.position.distanceTo(V(0,1.83,-5.96)):t<99.9?cam.position.distanceTo(V(0,1.29,-6.8)):t<105.8?cam.position.distanceTo(V(.16,1.76,-6.7)):t<114.93?cam.position.distanceTo(V(0,1.855,-6.235)):cam.position.distanceTo(V(4.6,.91,-5.22))
    fx.focus=[range,ss(t,85.5,89)*(t>114.9?8:t>109?10:5.5)]
  }
  fx.shot=[61.24,63.21,66.87,80.1,90.36,99.9,102.87,105.8,114.93,118.48].filter(v=>t>=v).length
 }
 return {animate,view}
}