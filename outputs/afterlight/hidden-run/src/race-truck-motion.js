import {MathUtils,Quaternion,Vector3} from 'three'
import {deckHeight} from './race-decks.js'

const {lerp,smoothstep:ss}=MathUtils,{sin,cos,atan}=Math
export const kingpin=-6.86
export const frontAxles=[-12.38,-7.644,-6.076],rearAxles=[6.377,7.954,9.531,11.108]
export const truckPeriod=13.6
const dt=1/180,axis=new Vector3(0,1,0)
const rearOffset=8.7425-kingpin
const parameters=[
  {coast:.836,braking:2.038,speed:16.22,hold:4.49,pull:3.54,swing:.588},
  {coast:.694,braking:2.167,speed:17.27,hold:4.13,pull:3.78,swing:.624}
]
// A distance-integrated, braked tractor tows a free-yaw trailer. The rear
// axle group's lateral velocity is constrained to zero at the contact patch.
// Uniform substeps also make the splats and tyre marks repeatable on replay.
function solve({coast,braking,speed,hold,pull,swing}){
  const rows=[]
  let v=speed,u=0,roll=0,tRoll=0,dive=0,tDive=0,pitchSpeed=0,rollSpeed=0,cartSpeed=0,loadSpeed=0
  const stop=coast+braking
  const brakeRamp=.182
  const drag=speed/(braking-brakeRamp)
  const spring=(a,v,target,k,c)=>v+((target-a)*k-v*c)*dt
  let spin=0
  for(let i=0;i<=Math.ceil(11*180);i++){
    const time=i*dt,t=time-coast
    const demand=ss(t,0,brakeRamp)*(1-ss(t,braking-brakeRamp,braking))
    const gas=ss(time,hold,hold+.47)*(1-ss(v,11.2,15.4))
    const acc=pull*gas-drag*demand
    const next=(time>=stop&&time<=hold)?0:Math.max(0,v+acc*dt)
    const ds=(v+next)*dt*.5
    u+=ds
    const slip=demand*.22*(1+.21*sin(71.4*time))*ss(v,.41,3.2)
    spin+=ds*(1-slip)
    pitchSpeed=spring(dive,pitchSpeed,-acc*.0045,155,9)
    dive+=pitchSpeed*dt
    cartSpeed=spring(tDive,cartSpeed,-acc*.00087,98,6)
    tDive+=cartSpeed*dt
    rows.push({time,u,spin,v:next,acc,demand,gas,slip,dive,tDive})
    v=next
  }
  const atStop=rows[Math.ceil(stop/dt)],mark=atStop.u
  let yaw=0,trailer=0,X=0,Z=0,trailerSpin=0
  for(const row of rows){
    const progress=row.u-mark
    const old=yaw,prior=trailer
    yaw=swing*ss(progress,-17.9,-1.1)*(1-ss(progress,-.6,11))-.295*ss(progress,4,17)*(1-ss(progress,22,36))
    const ds=row.v*dt
    const slip=yaw-trailer
    trailer+=sin(slip)*ds/rearOffset
    const turn=(yaw-old)/dt
    trailerSpin+=ds*cos(slip)*(1-.13*row.demand)
    X-=cos(yaw)*ds
    Z+=sin(yaw)*ds
    rollSpeed=spring(roll,rollSpeed,row.v*turn*.0062,94,7.5)
    roll+=rollSpeed*dt
    loadSpeed=spring(tRoll,loadSpeed,row.v*(trailer-prior)/dt*.0081,57,5.35)
    tRoll+=loadSpeed*dt
    const steer=atan(5.52*turn/Math.max(.33,row.v))
    Object.assign(row,{X,Z,yaw,trailer,trailerSpin,steer,roll,tRoll})
  }
  const ox=kingpin-atStop.X,oz=.88-atStop.Z
  for(const row of rows){row.X+=ox;row.Z+=oz}
  return rows
}
const states=parameters.map(solve)
export function createTrucks(){
  return [2170,2394].map((s,index)=>({s,index,at:-1,x:29,active:false}))
}
export function sampleTruck(a,time){
  const list=states[a.index||0],end=list.length-1
  const n=Math.max(0,Math.min(end,time/dt)),i=Math.min(end-1,Math.floor(n)),u=n-i
  const v=list[i],w=list[i+1]
  for(const key in v)a[key]=lerp(v[key],w[key],u)
  a.x=a.X-kingpin
  a.active=time>=0&&a.x>=-41
  return a
}
export function moveTrucks(game,signal){
  for(const a of game.trucks){
    if(a.at<0&&game.player.s>=a.s-155){
      a.at=game.elapsed
      if(game.player.level||game.player.gate?.to===1)signal('horn')
    }
    if(a.at>=0)sampleTruck(a,(game.elapsed-a.at)%truckPeriod)
  }
}
// Render and Rapier both place the kingpin against this same centreline.
export function truckBodies(game,track,movingBody,shape){
  function pose(i,front){
    const a=game.trucks[i]
    if(!a.active)return null
    const r=track.angle(a.s),p=track.at(a.s,a.X,deckHeight(a.s,1)+.012)
    p.x-=sin(r)*a.Z
    p.z+=cos(r)*a.Z
    const q=new Quaternion().setFromAxisAngle(axis,(front?a.yaw:a.trailer)-r)
    return {p,q}
  }
  const piece=(x,y,w,h,d)=>shape(w,h,d,x-kingpin,y)
  game.trucks.forEach((_,i)=>{
    movingBody('truck',[
      piece(-10.11,1.06,9.42,1.87,2.39),
      piece(-13.226,2.378,2.91,1.16,1.77),
      piece(-10.175,3.08,3.427,2.45,2.44),
      piece(-5.47,1.13,.2,2.24,2.43)
    ],()=>pose(i,true))
    movingBody('truck',[
      piece(2.14,2.425,19.23,.35,2.54),
      piece(2.16,3.782,18.98,2.4,2.53),
      piece(8.644,1.16,6.366,2.26,2.38),
      piece(5.55,1.15,.18,2.28,2.31)
    ],()=>pose(i,false))
  })
}
