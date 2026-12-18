// Used only by browser tests and the optional offline video capture. This
// virtual gamepad reads telemetry; the HTML contains no player auto-driver.
import {createTrack} from './src/race-path.js'
const track=createTrack()
const map=Array.from({length:5560},(_,s)=>{
  const p=track.at(s)
  return [p.x,p.z,Math.cos(track.angle(s)),Math.sin(track.angle(s))]
})
function control(r,lower,points){
  const s=r.s,v=r.speed
  let x=s<330?-3.5:s<919?-3.7:s<1048?-2.1:s<1205?6.4:s<1270?2.5:s<1350?.2:s<1650?-4.2:
    s<1820?-4:s<2470?-6:s<2570?-3:s<3205?9.75:s<3500?3:s<3900?-7:s<4400?6:s<4940?2:-2.7
  if(lower&&s<2580)x=s<330?4.1:s<594?-2.9:s<753?8.3:s<911?-6.39:s<1048?-1.1:s<1205?6.4:s<1270?2.5:s<1350?.2:s<1600?-5:s<1780?-4:s<2015?7:s<2425?0:6
  const ahead=Math.max(0,Math.min(5558,s+8+.48*v)),i=Math.floor(ahead),t=ahead-i
  const value=j=>points[i][j]*(1-t)+points[i+1][j]*t
  const X=value(0)+x*value(2)-r.position[0],Z=value(1)+x*value(3)-r.position[2]
  const a=Math.atan2(X,-Z)-r.heading
  const delta=Math.atan2(5.232*Math.sin(a),Math.max(1,Math.hypot(X,Z)))/Math.max(.045,.521/(1+.0085*v*v))
  const limit=s>1380&&s<1702?42:s>=1702&&s<2020?34:s>2455&&s<2960?(lower?33:30):s>2960&&s<3500?36:51
  return {axes:[Math.sign(delta)*(.085+Math.min(.915,Math.abs(delta)*.97))],
    buttons:{7:{value:+(v<limit)},6:{value:+(v>limit+1.4)}}}
}
export const steer=(r,lower=false)=>control(r,lower,map)
export function driverSource(lower=false){
  return '(()=>{const points='+JSON.stringify(map)+';let pad=null;const control='+control.toString()+
    ';Object.defineProperty(navigator,"getGamepads",{value:()=>[pad]});window.testDrive=(r,view)=>{pad=r.stage==="race"?control(r,'+lower+',points):null;if(view){pad??={axes:[0]};pad.axes[2]=view[0];pad.axes[3]=view[1]}}})()'
}
