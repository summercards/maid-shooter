import * as T from 'three'
const {clamp,lerp,smoothstep:ss}=T.MathUtils
// The origin is the foot of the trapdoor. Station and distance are independent of time.
export function serviceRail(){
 const length=1740, bearing=new Float64Array(length+1),x=bearing.slice(),z=bearing.slice()
 x[length]=0;z[length]=95
 const bends=[[80,185,-35],[249,374,57],[451,588,-52],[665,760,37],[808,938,49],[968,1098,-69],[1120,1236,37],[1285,1400,-55],[1486,1620,31]]
 for(let i=0;i<=length;i++)bearing[i]=bends.reduce((sum,[a,b,d])=>sum+ss(i,a,b)*d*Math.PI/180,0)
 for(let i=length-1;i>=0;i--){
   const a=(bearing[i]+bearing[i+1])*.5
   x[i]=x[i+1]-Math.sin(a);z[i]=z[i+1]+Math.cos(a)
 }
 function at(s,u=0,h=0,out=new T.Vector3()){
   const i=clamp(Math.floor(s),0,length-1),k=s-i,a=lerp(bearing[i],bearing[i+1],k)
   return out.set(lerp(x[i],x[i+1],k)+u*Math.cos(a),h-10+10*ss(s,1680,1740),lerp(z[i],z[i+1],k)+u*Math.sin(a))
 }
 return {length,at,angle(s){const i=clamp(Math.floor(s),0,length-1);return lerp(bearing[i],bearing[i+1],s-i)}}
}
// Fixed-step longitudinal dynamics. Lateral constraint applies only on the secret rail.
// Wheel rotations, engine speed, braking and all events derive from player progress.
export function backwardDrive(){
 const path=serviceRail()
 let acc=0
 const h={path,active:false,stage:'grid',s:-46,v:0,wheel:0,age:0,film:0,fold:0,passed:false,key:false,score:0}
 function begin(p){
   Object.assign(h,{active:true,stage:'hatch',v:Math.max(1,-p.zSpeed),s:-46+(-p.s-10),trackOffset:1.75-p.x,
     wheel:p.wheels.x,age:0,film:8.6,fold:0,passed:false,key:false,score:0,initial:p.heading})
   acc=0
 }
 function step(dt,throttle,brake){
   acc+=Math.min(dt,.3)
   while(acc>=1/120){
    const d=1/120;acc-=d;h.age+=d
    if(h.stage==='park'||h.stage==='visor'){
      h.film+=d
      h.passed=h.film>=64.2
      h.key=h.film>=106.4
      h.score=h.film>=126.45?5432:0
      if(h.film>=129.05)h.stage='visor'
      continue
    }
    h.fold=ss(h.age,.24,1.68)
    const {s,v}=h,curve=Math.abs(path.angle(s+10)-path.angle(s-10))*.05
    const max=36.9-210*curve
    const force=throttle*(12.65-.0033*v*v)-.006*v*v-(throttle<.08?8.2:0)-brake*13
    const next=clamp(v+d*force,0,Math.min(max,10.1+27*ss(s,-44,54)))
    const ds=(v+next)*.5*d
    h.wheel+=ds/.357;h.s+=ds;h.v=next
    h.film=h.s<0?8.6+3.5*ss(h.s,-46,0):12.1+h.s/1740*47.95
    if(h.s>=0)h.stage='rail'
    if(h.s>=1680)h.stage='ramp'
    if(h.s>=1740){h.s=1740;h.stage='park';h.film=60.05;h.arrival=next}
   }
 }
 return Object.assign(h,{step,begin,reset(){h.active=false;h.stage='grid';h.score=0;h.key=h.passed=false}})
}